"""ML foundation: forecasting baselines, quantile ensemble, metrics, training."""

from urbanpulse.ml.baselines import (
    ALL_BASELINES,
    LinearTrendBaseline,
    PersistenceBaseline,
    RollingMeanBaseline,
    SeasonalNaiveBaseline,
)
from urbanpulse.ml.metrics import (
    interval_coverage,
    mae,
    pinball_loss,
    rmse,
    skill_vs_baseline,
    smape,
    summarize,
)
from urbanpulse.ml.quantile import QuantileEnsembleModel
from urbanpulse.ml.training import train_and_evaluate

__all__ = [
    "ALL_BASELINES",
    "LinearTrendBaseline",
    "PersistenceBaseline",
    "RollingMeanBaseline",
    "SeasonalNaiveBaseline",
    "QuantileEnsembleModel",
    "train_and_evaluate",
    "mae",
    "rmse",
    "smape",
    "interval_coverage",
    "pinball_loss",
    "skill_vs_baseline",
    "summarize",
]
