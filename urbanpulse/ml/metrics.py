"""Forecast evaluation metrics: point accuracy, interval coverage, skill."""

from __future__ import annotations

import numpy as np
import pandas as pd


def mae(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.mean(np.abs(np.asarray(y_true) - np.asarray(y_pred))))


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((np.asarray(y_true) - np.asarray(y_pred)) ** 2)))


def smape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Symmetric MAPE in [0, 2]; 0 when both true and predicted are 0."""
    a, b = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    denom = np.abs(a) + np.abs(b)
    num = 2 * np.abs(a - b)
    # masked division: avoids divide warnings where denom == 0 (0/0 -> 0)
    return float(np.mean(np.divide(num, denom, out=np.zeros_like(num), where=denom > 0)))


def interval_coverage(y_true: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> float:
    """Empirical fraction of observations inside the [lower, upper] interval."""
    a = np.asarray(y_true, dtype=float)
    lo, hi = np.asarray(lower, dtype=float), np.asarray(upper, dtype=float)
    return float(np.mean((a >= lo) & (a <= hi)))


def pinball_loss(y_true: np.ndarray, y_pred: np.ndarray, quantile: float) -> float:
    """Quantile (pinball) loss for a single quantile level."""
    a, b = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    err = a - b
    return float(np.mean(np.where(err >= 0, quantile * err, (quantile - 1) * err)))


def skill_vs_baseline(
    y_true: np.ndarray,
    pred: np.ndarray,
    baseline: np.ndarray,
    metric=mae,
) -> float:
    """Relative skill of ``pred`` over ``baseline`` (positive = better)."""
    base_err = metric(y_true, baseline)
    if base_err == 0:
        return 0.0
    return float(1.0 - metric(y_true, pred) / base_err)


def summarize(y_true, pred, lower, upper, baseline) -> dict:
    """One dict of every headline metric for a horizon/model combination."""
    return {
        "mae": mae(y_true, pred),
        "rmse": rmse(y_true, pred),
        "smape": smape(y_true, pred),
        "interval_coverage": interval_coverage(y_true, lower, upper),
        "skill_vs_baseline_mae": skill_vs_baseline(y_true, pred, baseline),
        "n": int(len(y_true)),
    }


def metrics_table(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(rows)
