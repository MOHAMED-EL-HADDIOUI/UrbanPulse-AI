"""Spatial feature transforms.

Neighborhood aggregates come from the zone neighbor graph (registry) and use
only the *previous* hour of neighbors, so no information from the target hour
leaks in. Zone static attributes come from the immutable zone registry.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from urbanpulse.zones.registry import load_zones, zone_neighbors

PROFILE_CATEGORIES = ["airport", "hub", "industrial", "quiet", "residential", "spoke"]


def _neighbor_hour_table(df: pd.DataFrame, value_col: str) -> pd.DataFrame:
    """zone_id, window_start_utc, value shifted back one hour for neighbor joins."""
    t = df[["zone_id", "window_start_utc", value_col]].copy()
    t["window_start_utc"] = t["window_start_utc"] + pd.Timedelta(hours=1)
    return t.rename(columns={value_col: "_value"})


def add_spatial_features(
    df: pd.DataFrame,
    target_col: str = "trip_count",
    pm_col: str = "pm25_mean",
) -> pd.DataFrame:
    """Append neighborhood-aggregate and zone-static columns to ``df``."""
    zones = load_zones()
    neighbors = zone_neighbors()
    d = df.sort_values(["zone_id", "window_start_utc"]).reset_index(drop=True).copy()

    # --- neighborhood aggregates (previous hour of neighbors) --------------
    nb_target = _neighbor_hour_table(d, target_col)
    nb_pm = _neighbor_hour_table(d, pm_col) if pm_col in d.columns else None

    nb_mean_target: dict[tuple[str, object], float] = {}
    nb_mean_pm: dict[tuple[str, object], float] = {}
    for zid, nbrs in neighbors.items():
        if not nbrs:
            continue
        sub_t = nb_target[nb_target["zone_id"].isin(nbrs)]
        grp = sub_t.groupby("window_start_utc")["_value"].mean()
        for ts, v in grp.items():
            nb_mean_target[(zid, ts)] = float(v)
        if nb_pm is not None:
            sub_p = nb_pm[nb_pm["zone_id"].isin(nbrs)]
            grp_p = sub_p.groupby("window_start_utc")["_value"].mean()
            for ts, v in grp_p.items():
                nb_mean_pm[(zid, ts)] = float(v)

    keys = list(zip(d["zone_id"], d["window_start_utc"], strict=False))
    d["nb_trip_mean_prev1h"] = pd.Series(
        [nb_mean_target.get(k, np.nan) for k in keys], index=d.index, dtype="float64"
    )
    prev_target = d.groupby("zone_id")[target_col].shift(1)
    d["nb_trip_ratio"] = np.where(
        d["nb_trip_mean_prev1h"] > 0,
        prev_target.to_numpy() / d["nb_trip_mean_prev1h"].to_numpy(),
        np.nan,
    )
    if nb_pm is not None:
        d["nb_pm25_mean_prev1h"] = pd.Series(
            [nb_mean_pm.get(k, np.nan) for k in keys], index=d.index, dtype="float64"
        )
    else:
        d["nb_pm25_mean_prev1h"] = np.nan

    # --- zone static attributes (registry) ----------------------------------
    d["borough"] = d["zone_id"].map(lambda z: zones[z].borough if z in zones else "unknown")
    d["zone_profile"] = d["zone_id"].map(lambda z: zones[z].profile if z in zones else "unknown")
    d["hub_score"] = (
        d["zone_id"].map(lambda z: zones[z].hub_score if z in zones else 0.0).astype("float32")
    )
    d["base_trips_per_hour"] = (
        d["zone_id"]
        .map(lambda z: zones[z].base_trips_per_hour if z in zones else 0.0)
        .astype("float32")
    )
    d["lat"] = d["zone_id"].map(lambda z: zones[z].lat if z in zones else np.nan)
    d["lon"] = d["zone_id"].map(lambda z: zones[z].lon if z in zones else np.nan)

    # one-hot profile (fixed category order -> stable column names)
    for cat in PROFILE_CATEGORIES:
        d[f"profile_{cat}"] = (d["zone_profile"] == cat).astype("int8")

    return d
