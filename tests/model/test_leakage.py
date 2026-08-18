"""Leakage safety: lags/rolling/labels use only past or future-relative data."""

from __future__ import annotations

import numpy as np
import pandas as pd

from urbanpulse.features.temporal import add_temporal_features


def _single_zone(n=120):
    hours = pd.date_range("2026-05-01", periods=n, freq="h", tz="UTC")
    rng = np.random.default_rng(3)
    return pd.DataFrame(
        {
            "zone_id": "TZ-001",
            "window_start_utc": hours,
            "trip_count": 100 + np.arange(n, dtype=float) + rng.normal(0, 1, n),
        }
    )


def test_lag_1h_is_previous_hour():
    d = add_temporal_features(_single_zone())
    assert np.isnan(d["lag_1h"].iloc[0])
    np.testing.assert_array_equal(
        d["lag_1h"].iloc[1:].to_numpy(), d["trip_count"].iloc[:-1].to_numpy()
    )


def test_lag_24h_is_same_hour_yesterday():
    d = add_temporal_features(_single_zone())
    np.testing.assert_array_equal(
        d["lag_24h"].iloc[24:].to_numpy(), d["trip_count"].iloc[:-24].to_numpy()
    )
    assert d["lag_24h"].iloc[:24].isna().all()


def test_rolling_window_ends_one_hour_before_cutoff():
    d = add_temporal_features(_single_zone())
    k = 50
    expected = d["trip_count"].iloc[k - 4 : k].mean()  # hours k-4..k-1, NOT k
    assert d["roll_4h_mean"].iloc[k] == expected
    # windows longer than history are NaN, never silently shorter
    assert d["roll_168h_mean"].iloc[:168].isna().all()


def test_labels_look_forward():
    d = add_temporal_features(_single_zone())
    d["y_h1"] = d.groupby("zone_id")["trip_count"].shift(-1)
    assert d["y_h1"].iloc[0] == d["trip_count"].iloc[1]
    assert np.isnan(d["y_h1"].iloc[-1])


def test_calendar_columns_correct():
    d = add_temporal_features(_single_zone())
    first = pd.Timestamp("2026-05-01", tz="UTC")  # a Friday
    assert d["hour_of_day"].iloc[0] == 0
    assert d["day_of_week"].iloc[0] == first.dayofweek
    assert d["is_weekend"].iloc[0] == (first.dayofweek >= 5)
    # cyclical encoding lies on the unit circle
    r = (d["hour_sin"] ** 2 + d["hour_cos"] ** 2).to_numpy()
    np.testing.assert_allclose(r, np.ones(len(d)), atol=1e-5)


def test_multi_zone_sorted_output():
    a = _single_zone(48)
    b = _single_zone(48)
    b["zone_id"] = "TZ-002"
    b["trip_count"] += 500
    d = add_temporal_features(pd.concat([b, a], ignore_index=True))
    # sorted by zone then time; lags never cross zone boundaries
    first_block = d[d["zone_id"] == "TZ-001"]
    assert first_block["lag_1h"].iloc[0] != first_block["trip_count"].iloc[0]
    assert np.isnan(first_block["lag_1h"].iloc[0])
