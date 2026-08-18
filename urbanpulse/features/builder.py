"""Feature + label pipeline: assemble the zone-hour dataset for training.

``build_training_dataset`` turns the gold zone-hour table into a labeled,
leakage-safe dataset:

- temporal features (lags/rolling/calendar), spatial features (neighborhood +
  static zone attributes), cross-domain features (AQ, events, freshness);
- multi-horizon forward labels ``y_h{1,3,6}`` (trip volume 1/3/6h ahead);
- ``split_time_based`` honors the configured train/validation windows and
  guarantees no test timestamp precedes a training timestamp.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from urbanpulse.data import lakehouse
from urbanpulse.features.spatial import add_spatial_features
from urbanpulse.features.temporal import HORIZON_MINUTES, add_temporal_features
from urbanpulse.settings import Settings

log = logging.getLogger("urbanpulse.features")

TARGET_COL = "trip_count"

FEATURE_COLUMNS = [
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "day_of_month",
    "hour_sin",
    "hour_cos",
    "lag_1h",
    "lag_2h",
    "lag_3h",
    "lag_24h",
    "lag_48h",
    "lag_168h",
    "roll_4h_mean",
    "roll_4h_std",
    "roll_24h_mean",
    "roll_168h_mean",
    "ratio_vs_prev_day",
    "nb_trip_mean_prev1h",
    "nb_trip_ratio",
    "nb_pm25_mean_prev1h",
    "hub_score",
    "base_trips_per_hour",
    "lat",
    "lon",
    "profile_airport",
    "profile_hub",
    "profile_industrial",
    "profile_quiet",
    "profile_residential",
    "profile_spoke",
    "pm25_mean",
    "pm25_flag_imputed",
    "pm25_rolling_24h",
    "pm25_delta_6h",
    "data_age_minutes",
    "event_count",
    "event_count_lag1",
    "event_count_roll24h",
]

LABEL_COLUMNS = ["y_h1", "y_h3", "y_h6"]


@dataclass(frozen=True)
class FeatureSet:
    """Training-ready dataset with explicit splits and provenance metadata."""

    data: pd.DataFrame
    feature_columns: list[str]
    label_columns: list[str]
    meta: dict


def add_cross_domain_features(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-domain features: AQ freshness/momentum, event volume (leakage-safe)."""
    d = df.copy()
    d["pm25_flag_imputed"] = (d.get("pm25_flag") == "imputed").astype("int8")
    grp = d.groupby("zone_id")["pm25_mean"]
    d["pm25_rolling_24h"] = grp.transform(lambda s: s.shift(1).rolling(24, min_periods=24).mean())
    d["pm25_delta_6h"] = d["pm25_mean"] - grp.shift(6)
    d["event_count"] = d.get("event_count", pd.Series(0, index=d.index)).fillna(0).astype("float64")
    d["event_count_lag1"] = d.groupby("zone_id")["event_count"].shift(1)
    d["event_count_roll24h"] = d.groupby("zone_id")["event_count"].transform(
        lambda s: s.shift(1).rolling(24, min_periods=1).sum()
    )
    d["data_age_minutes"] = d.get("data_age_minutes", pd.Series(9.0, index=d.index))
    return d


def _add_labels(df: pd.DataFrame, target_col: str = TARGET_COL) -> pd.DataFrame:
    d = df.copy()
    g = d.groupby("zone_id", sort=False)[target_col]
    for name, minutes in HORIZON_MINUTES.items():
        d[f"y_{name}"] = g.shift(-(minutes // 60))
    return d


def build_training_dataset(
    settings: Settings,
    gold: pd.DataFrame | None = None,
    *,
    write: bool = True,
) -> FeatureSet:
    """Assemble features + labels from the gold table; optionally persist it."""
    if gold is None:
        gold = lakehouse.read_table(settings.gold_dir, "zone_hour_features_base")
    if gold.empty:
        raise RuntimeError("Gold table is empty; run the data pipeline first")

    d = gold.copy()
    d = add_temporal_features(d, target_col=TARGET_COL)
    d = add_cross_domain_features(d)
    d = add_spatial_features(d, target_col=TARGET_COL)
    d = _add_labels(d)

    feature_columns = [c for c in FEATURE_COLUMNS if c in d.columns]
    missing = [c for c in FEATURE_COLUMNS if c not in d.columns]
    if missing:
        log.warning("Expected features missing from dataset: %s", missing)

    meta = {
        "rows": len(d),
        "zones": int(d["zone_id"].nunique()),
        "period": {
            "start": str(d["window_start_utc"].min()),
            "end": str(d["window_start_utc"].max()),
        },
        "feature_columns": feature_columns,
        "label_columns": LABEL_COLUMNS,
        "target_col": TARGET_COL,
        "horizon_minutes": HORIZON_MINUTES,
        "null_rate": {
            c: float(np.isnan(d[c]).mean()) for c in feature_columns if d[c].dtype.kind == "f"
        },
    }
    if write:
        lakehouse.write_table(
            d,
            settings.serving_dir,
            "zone_hour_features_labeled",
            partition_col="zone_id",
            manifest_dir=settings.manifests_dir,
            extra_meta={"feature_columns": feature_columns, "label_columns": LABEL_COLUMNS},
        )
        (settings.manifests_dir / "feature_meta.json").write_text(
            json.dumps(meta, indent=2, default=str), encoding="utf-8"
        )
    return FeatureSet(
        data=d, feature_columns=feature_columns, label_columns=LABEL_COLUMNS, meta=meta
    )


def split_time_based(
    df: pd.DataFrame,
    settings: Settings,
    *,
    label_col: str = "y_h1",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Chronological train/val/test split driven by the config windows.

    test:  the final ``validation_window_days`` of data;
    val:   the ``validation_window_days`` immediately before test;
    train: the ``training_window_days`` before val.
    No test timestamp ever precedes a training timestamp.
    Rows without a valid label for ``label_col`` are dropped.
    """
    d = df.dropna(subset=[label_col]).copy()
    end = d["window_start_utc"].max()
    test_start = end - pd.Timedelta(days=settings.validation_window_days)
    val_start = test_start - pd.Timedelta(days=settings.validation_window_days)
    train_start = val_start - pd.Timedelta(days=settings.training_window_days)
    train = d[(d["window_start_utc"] >= train_start) & (d["window_start_utc"] < val_start)]
    val = d[(d["window_start_utc"] >= val_start) & (d["window_start_utc"] < test_start)]
    test = d[d["window_start_utc"] >= test_start]
    assert (
        train["window_start_utc"].max() <= val["window_start_utc"].min()
        if not (train.empty or val.empty)
        else True
    ), "train/val overlap"
    assert (
        val["window_start_utc"].max() <= test["window_start_utc"].min()
        if not (val.empty or test.empty)
        else True
    ), "val/test overlap"
    return train, val, test
