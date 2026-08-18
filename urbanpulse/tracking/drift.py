"""Data-drift monitoring via Population Stability Index (PSI).

Compares the feature distribution of a reference batch (training data) with a
current batch (recent zone-hours). Per-feature PSI is classified:

- ``< 0.10``  stable
- ``0.10-0.25`` warning
- ``> 0.25``  drift (flagged for retraining review)

Reports are written as JSON so the API and dashboards can surface them.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.tracking.drift")

BINS = 10
STABLE_MAX, WARN_MAX = 0.10, 0.25


def psi(reference: pd.Series, current: pd.Series, bins: int = BINS) -> float:
    """PSI between two samples. NaN-free numeric series expected."""
    ref = reference.dropna().to_numpy(dtype=float)
    cur = current.dropna().to_numpy(dtype=float)
    if len(ref) < 2 or len(cur) < 2:
        return 0.0
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:  # constant reference -> no drift signal
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf
    ref_counts, _ = np.histogram(ref, bins=edges)
    cur_counts, _ = np.histogram(cur, bins=edges)
    ref_p = np.clip(ref_counts / max(ref_counts.sum(), 1), 1e-4, None)
    cur_p = np.clip(cur_counts / max(cur_counts.sum(), 1), 1e-4, None)
    return float(np.sum((cur_p - ref_p) * np.log(cur_p / ref_p)))


def _classify(value: float) -> str:
    if value < STABLE_MAX:
        return "stable"
    return "warning" if value < WARN_MAX else "drift"


def monitor_drift(
    reference_df: pd.DataFrame,
    current_df: pd.DataFrame,
    feature_columns: list[str],
    settings: Settings = default_settings,
) -> dict:
    """Score drift for each feature; write + return the report."""
    rows = []
    for col in feature_columns:
        if col not in reference_df.columns or col not in current_df.columns:
            continue
        if reference_df[col].dtype.kind not in "if":
            continue
        value = psi(reference_df[col], current_df[col])
        rows.append({"feature": col, "psi": round(value, 4), "status": _classify(value)})

    drifted = [r["feature"] for r in rows if r["status"] == "drift"]
    report = {
        "generated_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "reference_rows": len(reference_df),
        "current_rows": len(current_df),
        "n_features": len(rows),
        "n_drifted": len(drifted),
        "drifted_features": drifted,
        "features": rows,
    }
    settings.ensure_dirs()
    out = settings.reports_dir / "drift_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    log.info(
        "Drift check: %d/%d features drifted (%s)",
        len(drifted),
        len(rows),
        ", ".join(drifted) if drifted else "none",
    )
    return report
