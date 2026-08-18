"""Training orchestration: split -> baselines -> quantile model -> evaluation.

Produces, per horizon (1h/3h/6h ahead): baseline metrics, the quantile
ensemble's metrics, interval coverage, and skill vs the best baseline. The
returned report is a plain dict so the experiment tracker (urbanpulse.tracking)
can log it verbatim.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from urbanpulse.features.builder import (
    LABEL_COLUMNS,
    build_training_dataset,
    split_time_based,
)
from urbanpulse.ml.baselines import ALL_BASELINES
from urbanpulse.ml.metrics import summarize
from urbanpulse.ml.quantile import QuantileEnsembleModel
from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.ml.training")


def _prep(df: pd.DataFrame, feature_columns: list[str]) -> pd.DataFrame:
    d = df.copy()
    d[feature_columns] = d[feature_columns].astype("float32")
    return d


def train_and_evaluate(
    settings: Settings = default_settings,
    *,
    horizons: tuple[int, ...] | None = None,
) -> dict:
    """Run the full forecasting training loop. Returns a metrics report dict."""
    fs = build_training_dataset(settings)
    df = fs.data
    feature_columns = fs.feature_columns
    horizons = horizons or settings.horizons_minutes
    horizon_labels = {60: "y_h1", 180: "y_h3", 360: "y_h6"}

    report: dict = {"backend": "unknown", "horizons": {}, "feature_columns": feature_columns}
    models: dict[str, QuantileEnsembleModel] = {}

    for minutes in horizons:
        label = horizon_labels.get(minutes)
        if label is None or label not in LABEL_COLUMNS:
            log.warning("No label for horizon %d minutes; skipping", minutes)
            continue
        train, val, test = split_time_based(df, settings, label_col=label)
        if train.empty or test.empty:
            log.warning(
                "Empty split for %s (train=%d, test=%d); skipping", label, len(train), len(test)
            )
            continue

        # ---- baselines ----------------------------------------------------
        best_baseline_name, best_mae = None, np.inf
        baseline_rows, baseline_preds = {}, {}
        for cls in ALL_BASELINES:
            bl = cls().fit(train, feature_columns, label)
            point, lo, hi = bl.predict(_prep(test, feature_columns))
            y = test[label].to_numpy(dtype=float)
            metrics = summarize(y, point, lo, hi, baseline=point)
            baseline_rows[bl.name] = metrics
            baseline_preds[bl.name] = point
            if metrics["mae"] < best_mae:
                best_mae, best_baseline_name = metrics["mae"], bl.name

        # ---- quantile ensemble ---------------------------------------------
        model = QuantileEnsembleModel().fit(train, feature_columns, label)
        point, lo, hi = model.predict(_prep(test, feature_columns))
        y = test[label].to_numpy(dtype=float)
        best_bl_pred = baseline_preds[best_baseline_name]
        metrics = summarize(y, point, lo, hi, baseline=best_bl_pred)
        report["backend"] = model.backend
        report["horizons"][label] = {
            "horizon_minutes": minutes,
            "model": metrics,
            "baselines": baseline_rows,
            "best_baseline": best_baseline_name,
            "feature_importance": model.feature_importance(),
            "rows": {"train": len(train), "val": len(val), "test": len(test)},
        }
        models[label] = model
        log.info(
            "%s: %s MAE=%.2f (best baseline %s MAE=%.2f), coverage=%.2f",
            label,
            model.backend,
            metrics["mae"],
            best_baseline_name,
            best_mae,
            metrics["interval_coverage"],
        )

    report["models"] = models
    return report
