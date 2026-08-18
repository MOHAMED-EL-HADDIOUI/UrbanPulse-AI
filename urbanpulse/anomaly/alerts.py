"""Alert engine: thresholds, severity, deduplication, persistence, evaluation.

Scored zone-hours from :class:`urbanpulse.anomaly.detector.AnomalyDetector`
become alerts when ``anomaly_score >= alert_threshold``. Consecutive hours in
the same zone are merged into a single alert event. Alerts append to a JSONL
store so the API can tail them and the dashboard can subscribe.

``evaluate_against_ground_truth`` scores precision/recall of the alerts
against the labeled injected events (offline evaluation harness).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.anomaly.alerts")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def severity_of(score: float) -> str:
    if score >= 0.9:
        return "critical"
    if score >= 0.8:
        return "high"
    if score >= 0.6:
        return "medium"
    return "low"


class AlertEngine:
    def __init__(self, settings: Settings = default_settings):
        self.settings = settings
        self.threshold = settings.anomaly_alert_threshold
        self.store_path = settings.reports_dir / "alerts.jsonl"

    # -- alerting -----------------------------------------------------------------
    def to_alerts(self, scored_df: pd.DataFrame) -> pd.DataFrame:
        """Threshold + merge consecutive hours per zone into alert events."""
        d = scored_df[scored_df["anomaly_score"] >= self.threshold].copy()
        if d.empty:
            return pd.DataFrame(
                columns=[
                    "alert_id",
                    "zone_id",
                    "start_utc",
                    "end_utc",
                    "peak_score",
                    "severity",
                    "reason",
                ]
            )
        d = d.sort_values(["zone_id", "window_start_utc"]).reset_index(drop=True)
        alerts = []
        for zone_id, grp in d.groupby("zone_id"):
            times = pd.to_datetime(grp["window_start_utc"], utc=True).tolist()
            scores = grp["anomaly_score"].to_numpy()
            reasons = [r for r in grp["anomaly_reason"].tolist() if r]
            run_start = 0
            for i in range(1, len(times) + 1):
                contiguous = i < len(times) and (times[i] - times[i - 1]) <= pd.Timedelta(hours=1)
                if contiguous:
                    continue
                run = slice(run_start, i)
                peak = float(scores[run].max())
                alerts.append(
                    {
                        "alert_id": f"AL-{zone_id}-{times[run_start]:%Y%m%d%H%M}",
                        "zone_id": zone_id,
                        "start_utc": times[run_start].isoformat(),
                        "end_utc": (times[i - 1] + pd.Timedelta(hours=1)).isoformat(),
                        "peak_score": round(peak, 3),
                        "severity": severity_of(peak),
                        "reason": reasons[run_start] if reasons else "multivariate outlier",
                    }
                )
                run_start = i
        return pd.DataFrame(alerts)

    # -- persistence ------------------------------------------------------------------
    def persist(self, alerts_df: pd.DataFrame) -> int:
        """Append alerts to the JSONL store, skipping already-seen alert_ids."""
        if alerts_df.empty:
            return 0
        seen: set[str] = set()
        if self.store_path.exists():
            for line in self.store_path.read_text(encoding="utf-8").splitlines():
                try:
                    seen.add(json.loads(line)["alert_id"])
                except (KeyError, json.JSONDecodeError):
                    continue
        fresh = [row for row in alerts_df.to_dict(orient="records") if row["alert_id"] not in seen]
        if not fresh:
            return 0
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        with self.store_path.open("a", encoding="utf-8") as fh:
            for row in fresh:
                row = {**row, "emitted_at_utc": _now()}
                fh.write(json.dumps(row, default=str) + "\n")
        log.info("Persisted %d new alerts", len(fresh))
        return len(fresh)

    def recent(self, limit: int = 50) -> list[dict]:
        if not self.store_path.exists():
            return []
        lines = self.store_path.read_text(encoding="utf-8").strip().splitlines()
        return [json.loads(line) for line in lines[-limit:]][::-1]

    # -- ground-truth evaluation ---------------------------------------------------
    def evaluate_against_ground_truth(
        self,
        alerts_df: pd.DataFrame,
        tolerance_hours: int = 2,
    ) -> dict:
        """Precision/recall of alerts vs labeled injected events."""
        gt_path = self.settings.manifests_dir / "injected_events.json"
        if not gt_path.exists():
            return {"available": False, "reason": "no injected_events.json (real-data mode)"}
        truth = pd.read_json(gt_path)
        if truth.empty or alerts_df.empty:
            return {
                "available": True,
                "n_events": len(truth),
                "n_alerts": len(alerts_df),
                "precision": 0.0 if len(alerts_df) else np.nan,
                "recall": 0.0,
            }
        tol = pd.Timedelta(hours=tolerance_hours)

        def overlaps(a_start, a_end, e_start, e_end) -> bool:
            return a_start <= e_end + tol and a_end >= e_start - tol

        def zone_matches(alert_zone, event) -> bool:
            return event["zone_id"] == "CITYWIDE" or alert_zone == event["zone_id"]

        n_tp_alerts = 0
        matched_events = set()
        for _, alert in alerts_df.iterrows():
            a0 = pd.Timestamp(alert["start_utc"])
            a1 = pd.Timestamp(alert["end_utc"])
            hit = False
            for idx, event in truth.iterrows():
                e0, e1 = pd.Timestamp(event["start_utc"]), pd.Timestamp(event["end_utc"])
                if zone_matches(alert["zone_id"], event) and overlaps(a0, a1, e0, e1):
                    hit = True
                    matched_events.add(idx)
            n_tp_alerts += int(hit)

        precision = n_tp_alerts / len(alerts_df) if len(alerts_df) else np.nan
        recall = len(matched_events) / len(truth) if len(truth) else np.nan
        return {
            "available": True,
            "n_events": int(len(truth)),
            "n_alerts": int(len(alerts_df)),
            "matched_events": int(len(matched_events)),
            "precision": round(float(precision), 3) if precision == precision else None,
            "recall": round(float(recall), 3) if recall == recall else None,
        }
