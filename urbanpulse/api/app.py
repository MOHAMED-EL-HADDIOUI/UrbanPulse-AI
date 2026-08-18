"""UrbanPulse API: FastAPI application exposing the full platform surface.

Endpoints:

- ``GET  /api/health``, ``GET /api/status``
- ``GET  /api/zones``, ``GET /api/zones/{zone_id}/current|history|forecast``
- ``GET  /api/alerts``
- ``POST /api/stream/replay``, ``GET /api/stream/stats``
- ``GET  /api/models``, ``GET /api/metrics/forecasting``, ``GET /api/drift``
- ``POST /api/decide``, ``POST /api/copilot/ask``
- ``WS   /ws/alerts`` - live alert feed for the dashboard

The no-build dashboard is served from ``/`` when ``static/`` exists.
"""

from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from urbanpulse import __version__
from urbanpulse.api.deps import (
    get_alert_engine,
    get_broker,
    get_copilot,
    get_decision_engine,
    get_registry,
    get_settings,
)
from urbanpulse.data import lakehouse
from urbanpulse.decision.engine import Constraints, DecisionEngine
from urbanpulse.llm.tools import call_tool
from urbanpulse.stream.processor import StreamProcessor
from urbanpulse.stream.replayer import HistoricalReplayer
from urbanpulse.zones.registry import load_zones

log = logging.getLogger("urbanpulse.api")


def _jsonable(obj) -> dict | list:
    return json.loads(json.dumps(obj, default=str))


class AskRequest(BaseModel):
    question: str


class DecideRequest(BaseModel):
    alert_ids: list[str] | None = None
    alerts: list[dict] | None = None
    budget_usd: float | None = None
    max_interventions: int | None = None


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    settings.ensure_dirs()
    log.info("UrbanPulse API starting (v%s)", __version__)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="UrbanPulse AI",
        version=__version__,
        description="Real-time multimodal urban intelligence and resilience platform",
        lifespan=lifespan,
    )
    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()] or ["*"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    _register_routes(app)
    static_dir = Path(__file__).resolve().parent.parent.parent / "static"
    if static_dir.exists():
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="dashboard")
    return app


def _register_routes(app: FastAPI) -> None:
    # --- health / status ----------------------------------------------------
    @app.get("/api/health")
    def health():
        # Liveness only: the process is up. Dependency state lives at /api/ready.
        return {"status": "ok", "version": __version__}

    @app.get("/api/ready")
    def ready():
        # Readiness: is the pipeline output available for serving?
        settings = get_settings()
        pipeline_ready = lakehouse.table_exists(settings.gold_dir, "zone_hour_features_base")
        return {
            "ready": pipeline_ready,
            "checks": {"pipeline_output": pipeline_ready},
        }

    @app.get("/api/status")
    def status():
        return call_tool("get_pipeline_status")

    # --- zones ----------------------------------------------------------------
    @app.get("/api/zones")
    def zones():
        gold = lakehouse.read_table(get_settings().gold_dir, "zone_hour_features_base")
        latest = {}
        if not gold.empty:
            last_ts = gold.groupby("zone_id")["window_start_utc"].transform("max")
            snap = gold[gold["window_start_utc"] == last_ts]
            latest = {r.zone_id: r for r in snap.itertuples()}
        rows = []
        for z in load_zones().values():
            row = {
                "zone_id": z.zone_id,
                "name": z.name,
                "borough": z.borough,
                "lat": z.lat,
                "lon": z.lon,
                "profile": z.profile,
                "hub_score": z.hub_score,
            }
            snap = latest.get(z.zone_id)
            if snap is not None:
                row.update(
                    {
                        "trip_count": int(snap.trip_count),
                        "pm25_mean": float(snap.pm25_mean),
                        "as_of_utc": str(snap.window_start_utc),
                    }
                )
            rows.append(row)
        return {"count": len(rows), "zones": rows}

    @app.get("/api/zones/{zone_id}/current")
    def zone_current(zone_id: str):
        gold = lakehouse.read_table(get_settings().gold_dir, "zone_hour_features_base")
        rows = gold[gold["zone_id"] == zone_id]
        if rows.empty:
            raise HTTPException(404, f"No data for zone {zone_id}")
        return _jsonable(rows.tail(1).to_dict(orient="records")[0])

    @app.get("/api/zones/{zone_id}/history")
    def zone_history(zone_id: str, hours: int = Query(default=48, ge=1, le=1080)):
        gold = lakehouse.read_table(get_settings().gold_dir, "zone_hour_features_base")
        rows = gold[gold["zone_id"] == zone_id].tail(int(hours))
        if rows.empty:
            raise HTTPException(404, f"No data for zone {zone_id}")
        cols = ["window_start_utc", "trip_count", "pm25_mean", "pm25_flag", "event_count"]
        return _jsonable(rows[[c for c in cols if c in rows.columns]].to_dict(orient="records"))

    @app.get("/api/zones/{zone_id}/forecast")
    def zone_forecast(zone_id: str, horizon: str = "y_h1"):
        result = call_tool("get_zone_forecast", zone_id=zone_id, horizon=horizon)
        if "error" in result:
            raise HTTPException(400, result["error"])
        return result

    # --- alerts -----------------------------------------------------------------
    @app.get("/api/alerts")
    def alerts(limit: int = Query(default=50, ge=1, le=1000)):
        return {"alerts": get_alert_engine().recent(limit=int(limit))}

    # --- streaming -----------------------------------------------------------------
    @app.post("/api/stream/replay")
    def stream_replay(hours: int = Query(default=24, ge=1, le=1080)):
        broker = get_broker()
        settings = get_settings()
        replayer = HistoricalReplayer(broker, settings)
        published = replayer.replay(hours=int(hours))
        processor = StreamProcessor(broker, settings)
        stats = {"consumed": 0, "duplicates": 0, "dead_letter": 0, "alerts": 0}
        for _ in range(50):  # bounded drain
            batch = processor.consume_batch(max_messages=500)
            for k in stats:
                stats[k] += batch[k]
            if batch["consumed"] == 0:
                break
        return {"published": published, "processed": stats}

    @app.get("/api/stream/stats")
    def stream_stats():
        broker = get_broker()
        return {"broker": type(broker).__name__, "topics": broker.stats()}

    # --- models / metrics / drift -----------------------------------------------------
    @app.get("/api/models")
    def models():
        registry = get_registry()
        return {"models": _jsonable(registry.list_models())}

    @app.get("/api/metrics/forecasting")
    def metrics_forecasting():
        return call_tool("get_model_metrics")

    @app.get("/api/drift")
    def drift():
        result = call_tool("get_drift_report")
        if "error" in result:
            raise HTTPException(404, result["error"])
        return result

    # --- decision engine ------------------------------------------------------------------
    @app.post("/api/decide")
    def decide(req: DecideRequest):
        engine = get_decision_engine()
        if req.alerts is not None:
            alerts = req.alerts
        else:
            store = get_alert_engine().recent(limit=500)
            if req.alert_ids:
                alerts = [a for a in store if a.get("alert_id") in set(req.alert_ids)]
            else:
                alerts = store[:5]
        if not alerts:
            raise HTTPException(400, "No alerts provided or found")
        # Honour per-request constraint overrides instead of silently using
        # the singleton engine's defaults.
        if req.budget_usd is not None or req.max_interventions is not None:
            base = engine.constraints
            constraints = Constraints(
                budget_usd=base.budget_usd if req.budget_usd is None else float(req.budget_usd),
                max_interventions=(
                    base.max_interventions
                    if req.max_interventions is None
                    else int(req.max_interventions)
                ),
                min_effectiveness=base.min_effectiveness,
                max_per_zone_per_day=base.max_per_zone_per_day,
            )
            engine = DecisionEngine(constraints)
        return {"plans": _jsonable(engine.recommend(alerts))}

    # --- copilot ------------------------------------------------------------------------------
    @app.post("/api/copilot/ask")
    def copilot_ask(req: AskRequest):
        return get_copilot().ask(req.question)

    # --- websocket alert feed -------------------------------------------------------------------
    @app.websocket("/ws/alerts")
    async def ws_alerts(ws: WebSocket):
        await ws.accept()
        settings = get_settings()
        store = settings.reports_dir / "alerts.jsonl"
        seen: set[str] = set()
        try:
            while True:
                if store.exists():
                    for line in store.read_text(encoding="utf-8").splitlines():
                        try:
                            alert = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        aid = alert.get("alert_id")
                        if aid and aid not in seen:
                            seen.add(aid)
                            await ws.send_json(alert)
                await asyncio.sleep(2.0)
        except WebSocketDisconnect:
            return


app = create_app()
