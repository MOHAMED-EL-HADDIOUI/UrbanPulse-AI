"""Anomaly detector: layered scoring, explainable reasons, score bounds."""

from __future__ import annotations

import numpy as np
import pandas as pd

from urbanpulse.anomaly.detector import AnomalyDetector
from urbanpulse.features.temporal import add_temporal_features


def _train_frame(seed=21):
    hours = pd.date_range("2026-05-01", periods=24 * 14, freq="h", tz="UTC")
    rng = np.random.default_rng(seed)
    rows = []
    for zid, base in (("TZ-001", 150.0), ("TZ-002", 300.0)):
        trips = base + 20 * np.sin(2 * np.pi * hours.hour / 24) + rng.normal(0, 6, len(hours))
        rows.append(
            pd.DataFrame(
                {
                    "zone_id": zid,
                    "window_start_utc": hours,
                    "trip_count": np.clip(trips, 0, None),
                    "pm25_mean": 10 + rng.normal(0, 1, len(hours)),
                    "pm25_flag": "measured",
                    "event_count": 0,
                }
            )
        )
    return add_temporal_features(pd.concat(rows, ignore_index=True))


def test_fit_and_score_bounds(tmp_settings):
    d = _train_frame()
    feats = ["lag_1h", "lag_24h", "roll_24h_mean", "hour_of_day", "trip_count"]
    det = AnomalyDetector(tmp_settings).fit(d, feats)
    scored = det.score(d)
    for col in ("anomaly_z", "anomaly_score", "anomaly_reason", "iso_forest_score"):
        assert col in scored.columns
    assert (scored["anomaly_score"] >= 0).all() and (scored["anomaly_score"] <= 1).all()


def test_extreme_outlier_flagged_with_reason(tmp_settings):
    d = _train_frame(seed=22)
    feats = ["lag_1h", "lag_24h", "roll_24h_mean", "hour_of_day", "trip_count"]
    det = AnomalyDetector(tmp_settings).fit(d, feats)
    outlier = d.copy()
    # blow up one mid-series hour for TZ-001 (has full lag history)
    idx = outlier.index[(outlier["zone_id"] == "TZ-001") & (outlier["lag_24h"].notna())][100]
    outlier.loc[idx, "trip_count"] = outlier.loc[idx, "trip_count"] * 10
    scored = det.score(outlier.iloc[[idx]])
    row = scored.iloc[0]
    assert row["anomaly_z"] >= 3
    assert "spike" in row["anomaly_reason"]
    assert row["anomaly_score"] > 0.5


def test_typical_hours_score_low(tmp_settings):
    d = _train_frame(seed=23)
    feats = ["lag_1h", "lag_24h", "roll_24h_mean", "hour_of_day", "trip_count"]
    det = AnomalyDetector(tmp_settings).fit(d, feats)
    scored = det.score(d)
    mature = scored[scored["lag_24h"].notna()]
    # the bulk of normal hours must sit well below the alert threshold
    assert mature["anomaly_score"].median() < tmp_settings.anomaly_alert_threshold
