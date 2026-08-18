"""Quantile ensemble: fit/predict invariants, backends, persistence."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import pytest

from urbanpulse.features.temporal import add_temporal_features
from urbanpulse.ml.quantile import QUANTILES, QuantileEnsembleModel

FEATS = ["lag_1h", "lag_24h", "roll_24h_mean", "hour_of_day"]


@pytest.fixture(scope="module")
def frame():
    hours = pd.date_range("2026-05-01", periods=24 * 20, freq="h", tz="UTC")
    rng = np.random.default_rng(5)
    rows = []
    for zid, base in (("TZ-001", 120.0), ("TZ-002", 260.0)):
        trips = base + 30 * np.sin(2 * np.pi * hours.hour / 24) + rng.normal(0, 5, len(hours))
        rows.append(
            pd.DataFrame(
                {
                    "zone_id": zid,
                    "window_start_utc": hours,
                    "trip_count": np.clip(trips, 0, None),
                }
            )
        )
    d = add_temporal_features(pd.concat(rows, ignore_index=True))
    d["y_h1"] = d.groupby("zone_id")["trip_count"].shift(-1)
    return d.dropna(subset=["y_h1"])


def test_quantile_constants():
    assert QUANTILES == {"lower": 0.05, "point": 0.50, "upper": 0.95}


def test_too_few_rows_raises(frame):
    with pytest.raises(ValueError, match="Too few training rows"):
        QuantileEnsembleModel().fit(frame.head(10), FEATS, "y_h1")


def test_fit_predict_invariants(frame):
    m = QuantileEnsembleModel().fit(frame, FEATS, "y_h1")
    assert m.backend in {"xgboost", "ridge"}
    point, lo, hi = m.predict(frame.head(50))
    assert (point >= 0).all()
    assert (lo >= 0).all()
    assert (lo <= point + 1e-6).all()
    assert (hi >= point - 1e-6).all()
    assert np.isfinite(point).all()


def test_ridge_fallback_path(frame, monkeypatch):
    monkeypatch.setitem(sys.modules, "xgboost", None)  # force ImportError
    m = QuantileEnsembleModel().fit(frame, FEATS, "y_h1")
    assert m.backend == "ridge"
    point, lo, hi = m.predict(frame.head(30))
    assert (lo <= point + 1e-6).all()
    assert (hi >= point - 1e-6).all()
    imp = m.feature_importance()
    assert set(imp) <= set(FEATS) and len(imp) > 0


def test_save_load_roundtrip(frame, tmp_path):
    m = QuantileEnsembleModel().fit(frame, FEATS, "y_h1")
    path = m.save(tmp_path / "m.pkl")
    m2 = QuantileEnsembleModel.load(path)
    a = m.predict(frame.head(20))
    b = m2.predict(frame.head(20))
    np.testing.assert_array_equal(a[0], b[0])


def test_feature_importance_sums(frame):
    m = QuantileEnsembleModel().fit(frame, FEATS, "y_h1")
    imp = m.feature_importance(top_n=4)
    assert imp
    if m.backend == "xgboost":
        assert sum(imp.values()) <= 1.0 + 1e-6
