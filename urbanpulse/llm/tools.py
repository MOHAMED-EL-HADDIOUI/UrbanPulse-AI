"""Typed, read-only tools the copilot may invoke.

The copilot never touches the database or lakehouse directly; it can only call
tools registered here, and only those on the runtime allowlist. Every tool is
read-only, returns plain JSON-serializable data, and validates its arguments.
This is the guardrail boundary: no writes, no deletions, no arbitrary queries.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from urbanpulse.data import lakehouse
from urbanpulse.settings import settings as default_settings
from urbanpulse.zones.registry import load_zones

log = logging.getLogger("urbanpulse.llm.tools")

ToolFn = Callable[..., dict[str, Any]]

_REGISTRY: dict[str, dict] = {}
ALLOWLIST = {
    "list_zones",
    "get_zone_forecast",
    "get_recent_alerts",
    "get_drift_report",
    "get_model_metrics",
    "get_pipeline_status",
}


def tool(name: str, description: str) -> Callable[[ToolFn], ToolFn]:
    def wrap(fn: ToolFn) -> ToolFn:
        _REGISTRY[name] = {"fn": fn, "description": description}
        return fn

    return wrap


def available_tools() -> dict[str, str]:
    return {name: spec["description"] for name, spec in _REGISTRY.items() if name in ALLOWLIST}


def call_tool(name: str, **kwargs) -> dict[str, Any]:
    """Invoke a tool by name. Unknown/blocked tools are refused explicitly."""
    if name not in _REGISTRY:
        return {"error": f"Unknown tool: {name}"}
    if name not in ALLOWLIST:
        return {"error": f"Tool {name} is not on the allowlist"}
    fn = _REGISTRY[name]["fn"]
    try:
        return fn(**kwargs)
    except TypeError as exc:
        return {"error": f"Invalid arguments for {name}: {exc}"}
    except Exception as exc:  # tools must never crash the copilot
        log.exception("Tool %s failed", name)
        return {"error": f"{name} failed: {type(exc).__name__}"}


# --- tool implementations -----------------------------------------------------


@tool("list_zones", "List monitored zones, optionally filtered by borough.")
def list_zones(borough: str | None = None) -> dict:
    zones = load_zones()
    rows = [
        {
            "zone_id": z.zone_id,
            "name": z.name,
            "borough": z.borough,
            "profile": z.profile,
            "hub_score": z.hub_score,
        }
        for z in zones.values()
        if borough is None or z.borough.lower() == str(borough).lower()
    ]
    return {"count": len(rows), "zones": rows}


@tool("get_zone_forecast", "Latest stored forecast for a zone and horizon.")
def get_zone_forecast(zone_id: str, horizon: str = "y_h1") -> dict:
    from urbanpulse.tracking.registry import ModelRegistry

    registry = ModelRegistry(default_settings)
    model = registry.load(f"forecast_{horizon}", stage="Production")
    if model is None:
        model = registry.load(f"forecast_{horizon}", stage="Staging")
        if model is None:
            return {"error": f"No model registered for {horizon}"}
    gold = lakehouse.read_table(default_settings.gold_dir, "zone_hour_features_base")
    zone = gold[gold["zone_id"] == zone_id]
    if zone.empty:
        return {"error": f"No data for zone {zone_id}"}
    from urbanpulse.features.builder import add_cross_domain_features
    from urbanpulse.features.spatial import add_spatial_features
    from urbanpulse.features.temporal import add_temporal_features

    latest = zone.tail(1).copy()
    d = add_temporal_features(latest)
    d = add_cross_domain_features(d)
    d = add_spatial_features(d)
    point, lo, hi = model.predict(d)
    return {
        "zone_id": zone_id,
        "horizon": horizon,
        "as_of_utc": str(latest["window_start_utc"].iloc[0]),
        "forecast_trip_count": round(float(point[0]), 1),
        "interval": [round(float(lo[0]), 1), round(float(hi[0]), 1)],
        "model_backend": getattr(model, "backend", "unknown"),
    }


@tool("get_recent_alerts", "Most recent anomaly alerts from the alert store.")
def get_recent_alerts(limit: int = 10) -> dict:
    from urbanpulse.anomaly.alerts import AlertEngine

    alerts = AlertEngine(default_settings).recent(limit=int(limit))
    return {"count": len(alerts), "alerts": alerts}


@tool("get_drift_report", "Latest feature-drift (PSI) report.")
def get_drift_report() -> dict:
    import json

    path = default_settings.reports_dir / "drift_report.json"
    if not path.exists():
        return {"error": "No drift report yet; run the training pipeline"}
    return json.loads(path.read_text(encoding="utf-8"))


@tool("get_model_metrics", "Evaluation metrics for registered models.")
def get_model_metrics() -> dict:
    from urbanpulse.tracking.registry import ModelRegistry

    registry = ModelRegistry(default_settings)
    out = {}
    for name, versions in registry.list_models().items():
        prod = next((v for v in versions if v["stage"] == "Production"), None)
        staged = next((v for v in versions if v["stage"] == "Staging"), None)
        entry = prod or staged
        if entry:
            out[name] = {
                "stage": entry["stage"],
                "version": entry["version"],
                "metrics": entry.get("metrics", {}),
            }
    return {"models": out}


@tool("get_pipeline_status", "Status of the last batch pipeline run.")
def get_pipeline_status() -> dict:
    import json

    path = default_settings.manifests_dir / "extraction_manifest.json"
    if not path.exists():
        return {"error": "Pipeline has not run yet"}
    manifest = json.loads(path.read_text(encoding="utf-8"))
    return {
        "generated_at_utc": manifest.get("generated_at_utc"),
        "city": manifest.get("city"),
        "period": manifest.get("period"),
        "sources": manifest.get("sources"),
        "quality": manifest.get("quality"),
    }
