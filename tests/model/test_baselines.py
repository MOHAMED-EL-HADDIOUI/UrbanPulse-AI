"""Baselines: shared interface, leakage-safe inputs, interval ordering."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from urbanpulse.features.temporal import add_temporal_features
from urbanpulse.ml.baselines import ALL_BASELINES


@pytest.fixture(scope="module")
def frame():
    hours = pd.date_range("2026-05-01", periods=24 * 10, freq="h", tz="UTC")
    rows = []
    rng = np.random.default_rng(11)
    for zid, base in (("TZ-001", 100.0), ("TZ-002", 250.0)):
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
    return d


@pytest.mark.parametrize("cls", ALL_BASELINES, ids=lambda c: c.name)
def test_baseline_interface(cls, frame):
    train = frame.iloc[: len(frame) // 2].dropna(subset=["y_h1"])
    test = frame.iloc[len(frame) // 2 :].dropna(subset=["y_h1"])
    bl = cls().fit(train, ["lag_1h", "lag_24h", "roll_24h_mean"], "y_h1")
    point, lo, hi = bl.predict(test)
    assert point.shape == lo.shape == hi.shape == (len(test),)
    assert (point >= 0).all()
    assert (lo <= point + 1e-9).all()
    assert (hi >= point - 1e-9).all()
    # predictions must be finite
    assert np.isfinite(point).all()


def test_persistence_equals_lag1(frame):
    from urbanpulse.ml.baselines import PersistenceBaseline

    bl = PersistenceBaseline().fit(frame, [], "y_h1")
    point, _, _ = bl.predict(frame)
    np.testing.assert_array_equal(
        point,
        np.nan_to_num(
            pd.to_numeric(frame["lag_1h"], errors="coerce").to_numpy(dtype=float), nan=0.0
        ),
    )


def test_seasonal_naive_falls_back_to_lag1():
    from urbanpulse.ml.baselines import SeasonalNaiveBaseline

    df = pd.DataFrame(
        {
            "zone_id": ["TZ-001"] * 3,
            "window_start_utc": pd.date_range("2026-05-01", periods=3, freq="h", tz="UTC"),
            "trip_count": [10.0, 20.0, 30.0],
            "lag_1h": [np.nan, 10.0, 20.0],
            "lag_24h": [np.nan, np.nan, np.nan],
            "y_h1": [20.0, 30.0, 40.0],
        }
    )
    bl = SeasonalNaiveBaseline().fit(df, [], "y_h1")
    point, _, _ = bl.predict(df)
    assert point[1] == 10.0 and point[2] == 20.0  # fell back to lag_1h
