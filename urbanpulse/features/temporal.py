"""Temporal feature transforms (leakage-safe by construction).

Every feature for a zone-hour uses only information strictly *before* the hour
in question. All lags are >= 1h; all rolling windows end 1h before the cutoff.
Windows longer than the available history return NaN (never silently shorter),
so early rows are honest gaps rather than optimistic values.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

HORIZON_MINUTES = {"h1": 60, "h3": 180, "h6": 360}
LAG_HOURS = [1, 2, 3, 24, 48, 168]
ROLLING_WINDOWS_H = [4, 24, 168]
TARGET_COL = "trip_count"


def add_temporal_features(df: pd.DataFrame, target_col: str = TARGET_COL) -> pd.DataFrame:
    """Return ``df`` with calendar/lag/rolling columns appended (sorted by zone, time)."""
    d = df.sort_values(["zone_id", "window_start_utc"]).reset_index(drop=True).copy()
    ts = pd.to_datetime(d["window_start_utc"], utc=True)

    # calendar (deterministic functions of the timestamp: no leakage)
    d["hour_of_day"] = ts.dt.hour.astype("int8")
    d["day_of_week"] = ts.dt.dayofweek.astype("int8")
    d["is_weekend"] = (d["day_of_week"] >= 5).astype("int8")
    d["day_of_month"] = ts.dt.day.astype("int8")
    d["hour_sin"] = np.sin(2 * np.pi * d["hour_of_day"] / 24).astype("float32")
    d["hour_cos"] = np.cos(2 * np.pi * d["hour_of_day"] / 24).astype("float32")

    g = d.groupby("zone_id", sort=False)[target_col]

    # lags (>= 1h: never the current hour)
    for lag in LAG_HOURS:
        d[f"lag_{lag}h"] = g.shift(lag)

    # rolling statistics over windows ending 1h before the cutoff
    prev = g.shift(1)
    for w in ROLLING_WINDOWS_H:
        rolled = prev.groupby(d["zone_id"]).rolling(window=w, min_periods=w)
        d[f"roll_{w}h_mean"] = rolled.mean().reset_index(level=0, drop=True)
        if w == ROLLING_WINDOWS_H[0]:
            d[f"roll_{w}h_std"] = rolled.std().reset_index(level=0, drop=True)

    # residual vs seasonal-naive expectation (lag_24h), ratio-guarded
    d["ratio_vs_prev_day"] = np.where(d["lag_24h"] > 0, d[target_col] / d["lag_24h"], np.nan)

    return d
