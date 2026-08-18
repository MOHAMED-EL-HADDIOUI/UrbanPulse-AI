"""Stream processor: consumes zone-hour events, scores them, emits alerts.

The processor is **idempotent**: it tracks the newest window processed per
zone and silently drops anything at or behind it (safe under redelivery).
Events that fail validation go to a dead-letter topic instead of blocking the
stream. Anomaly scoring reuses the registered model artifacts; when a
detector cannot be loaded it is refitted from the latest gold data.
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

import pandas as pd

from urbanpulse.anomaly.alerts import AlertEngine
from urbanpulse.anomaly.detector import AnomalyDetector
from urbanpulse.data import lakehouse
from urbanpulse.features.builder import add_cross_domain_features
from urbanpulse.features.spatial import add_spatial_features
from urbanpulse.features.temporal import add_temporal_features
from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings
from urbanpulse.stream.broker import (
    TOPIC_ALERTS,
    TOPIC_DEAD_LETTER,
    TOPIC_ZONE_HOUR,
    Broker,
)

log = logging.getLogger("urbanpulse.stream.processor")

REQUIRED_FIELDS = ("zone_id", "window_start_utc", "trip_count")


class StreamProcessor:
    def __init__(self, broker: Broker, settings: Settings = default_settings):
        self.broker = broker
        self.settings = settings
        self._processed_until: dict[str, pd.Timestamp] = {}
        self._detector: AnomalyDetector | None = None
        self._alert_engine = AlertEngine(settings)
        self._gold: pd.DataFrame | None = None

    # -- anomaly model access ----------------------------------------------------
    def _gold_table(self) -> pd.DataFrame:
        if self._gold is None:
            self._gold = lakehouse.read_table(self.settings.gold_dir, "zone_hour_features_base")
        return self._gold

    def _get_detector(self) -> AnomalyDetector:
        if self._detector is not None:
            return self._detector
        from urbanpulse.tracking.registry import ModelRegistry

        registry = ModelRegistry(self.settings)
        stored = registry.load("anomaly_detector", stage="Production")
        if stored is not None:
            self._detector = stored
            return stored
        log.info("No production anomaly detector; fitting from gold data")
        gold = self._gold_table()
        if gold.empty:
            raise RuntimeError("Cannot fit anomaly detector: gold table is empty")
        gold = self._enrich(gold)
        from urbanpulse.features import FEATURE_COLUMNS

        feature_columns = [c for c in FEATURE_COLUMNS if c in gold.columns]
        det = AnomalyDetector(self.settings).fit(gold, feature_columns)
        registry.register_model(
            "anomaly_detector",
            det,
            metrics={"fit_rows": len(gold)},
            params={"contamination": det.contamination},
            lineage={"source": "gold"},
        )
        registry.transition("anomaly_detector", 1, "Production")
        self._detector = det
        return det

    # -- feature enrichment for arbitrary zone-hour rows ---------------------------
    @staticmethod
    def _enrich(df: pd.DataFrame) -> pd.DataFrame:
        """Add the feature columns the detector expects (temporal+spatial+cross)."""
        d = add_temporal_features(df)
        d = add_cross_domain_features(d)
        d = add_spatial_features(d)
        return d

    # -- validation ------------------------------------------------------------------
    @staticmethod
    def _validate(payload: dict) -> str | None:
        for field in REQUIRED_FIELDS:
            if field not in payload or payload[field] is None:
                return f"missing field {field}"
        try:
            ts = pd.Timestamp(payload["window_start_utc"])
        except (ValueError, TypeError):
            return "invalid timestamp"
        if ts > pd.Timestamp.now(tz="UTC") + pd.Timedelta(hours=2):
            return "timestamp in the future"
        try:
            trips = float(payload["trip_count"])
        except (ValueError, TypeError):
            return "non-numeric trip_count"
        if trips < 0:
            return "negative trip_count"
        return None

    # -- idempotency -------------------------------------------------------------------
    def _is_duplicate(self, payload: dict) -> bool:
        zid = payload["zone_id"]
        ts = pd.Timestamp(payload["window_start_utc"])
        last = self._processed_until.get(zid)
        if last is not None and ts <= last:
            return True
        self._processed_until[zid] = ts
        return False

    # -- consumption -----------------------------------------------------------------------
    def consume_batch(self, max_messages: int = 500) -> dict:
        """Drain pending zone-hour events; returns processing stats."""
        queue = self.broker.subscribe(TOPIC_ZONE_HOUR)
        stats = {"consumed": 0, "duplicates": 0, "dead_letter": 0, "alerts": 0}
        valid: list[dict] = []
        while queue and stats["consumed"] < max_messages:
            msg = queue.popleft()
            stats["consumed"] += 1
            error = self._validate(msg.payload)
            if error:
                stats["dead_letter"] += 1
                self.broker.publish(
                    TOPIC_DEAD_LETTER,
                    key=msg.key,
                    payload={
                        "original": msg.payload,
                        "error": error,
                        "dlq_at_utc": datetime.now(UTC).isoformat(),
                    },
                )
                continue
            if self._is_duplicate(msg.payload):
                stats["duplicates"] += 1
                continue
            valid.append(msg.payload)

        if valid:
            stats["alerts"] = self._score_and_alert(valid)
        return stats

    def _score_and_alert(self, payloads: list[dict]) -> int:
        """Feature-join incoming events with recent history, then score."""
        incoming = pd.DataFrame(payloads)
        incoming["window_start_utc"] = pd.to_datetime(incoming["window_start_utc"], utc=True)
        incoming["trip_count"] = incoming["trip_count"].astype(float)
        incoming["pm25_mean"] = pd.to_numeric(incoming.get("pm25_mean"), errors="coerce")
        if "event_count" not in incoming.columns:
            incoming["event_count"] = 0

        gold = self._gold_table()
        history = pd.concat([gold, incoming], ignore_index=True)
        context = self._enrich(history)

        detector = self._get_detector()
        scored = detector.score(context)
        keys = set(zip(incoming["zone_id"], incoming["window_start_utc"], strict=False))
        fresh = scored[
            scored.apply(lambda r: (r["zone_id"], r["window_start_utc"]) in keys, axis=1)
        ]
        alerts = self._alert_engine.to_alerts(fresh)
        if not alerts.empty:
            self._alert_engine.persist(alerts)
            for alert in alerts.to_dict(orient="records"):
                self.broker.publish(
                    TOPIC_ALERTS,
                    key=str(alert["zone_id"]),
                    payload=json.loads(json.dumps(alert, default=str)),
                )
        return len(alerts)
