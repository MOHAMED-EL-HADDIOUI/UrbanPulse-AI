"""Quantile forecasting ensemble: XGBoost with a ridge fallback.

Predicts the 5th / 50th / 95th percentiles of future trip volume so every
forecast carries a calibrated uncertainty interval, not just a point estimate.
XGBoost is preferred; when it is not installed the model degrades to ridge
regression with empirical residual quantiles (same interface).
"""

from __future__ import annotations

import logging
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("urbanpulse.ml")

QUANTILES = {"lower": 0.05, "point": 0.50, "upper": 0.95}

_XGB_PARAMS = {
    "n_estimators": 350,
    "max_depth": 6,
    "learning_rate": 0.08,
    "subsample": 0.9,
    "colsample_bytree": 0.9,
    "min_child_weight": 5,
    "tree_method": "hist",
    "random_state": 42,
}


class QuantileEnsembleModel:
    """Quantile regression model with a unified fit/predict interface."""

    def __init__(self) -> None:
        self.backend: str = "unknown"
        self.feature_columns: list[str] = []
        self.label_col: str = ""
        self._models: dict[str, object] = {}
        self._resid_quantiles: dict[str, float] = {}

    # -- training -------------------------------------------------------------
    def fit(self, train_df: pd.DataFrame, feature_columns: list[str], label_col: str):
        self.feature_columns = list(feature_columns)
        self.label_col = label_col
        X = train_df[self.feature_columns].astype("float32")
        y = pd.to_numeric(train_df[label_col], errors="coerce")
        ok = y.notna()
        X, y = X[ok], y[ok].astype("float32")
        if len(X) < 50:
            raise ValueError(f"Too few training rows ({len(X)}) for {label_col}")

        try:
            import xgboost as xgb

            # XGBoost >= 3.0 renamed the quantile objective to reg:quantileerror.
            major = int(getattr(xgb, "__version__", "0").split(".")[0] or 0)
            objective = "reg:quantileerror" if major >= 3 else "reg:quantileregression"
            self.backend = "xgboost"
            for name, q in QUANTILES.items():
                model = xgb.XGBRegressor(objective=objective, quantile_alpha=q, **_XGB_PARAMS)
                model.fit(X, y)
                self._models[name] = model
        except ImportError:
            from sklearn.linear_model import Ridge

            log.warning("xgboost not installed; falling back to ridge quantile fallback")
            self.backend = "ridge"
            X_imp = X.fillna(0.0)
            point = Ridge(alpha=10.0).fit(X_imp, y)
            self._models["point"] = point
            resid = y.to_numpy() - point.predict(X_imp)
            self._resid_quantiles = {
                "lower": float(np.quantile(resid, QUANTILES["lower"])),
                "upper": float(np.quantile(resid, QUANTILES["upper"])),
            }
        return self

    # -- inference ------------------------------------------------------------
    def _x(self, df: pd.DataFrame) -> pd.DataFrame:
        return df[self.feature_columns].astype("float32")

    def predict(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return ``(point, lower, upper)`` clipped to >= 0."""
        if self.backend == "xgboost":
            preds = {name: self._models[name].predict(self._x(df)) for name in QUANTILES}
        else:
            point = self._models["point"].predict(self._x(df).fillna(0.0))
            preds = {
                "point": point,
                "lower": point + self._resid_quantiles["lower"],
                "upper": point + self._resid_quantiles["upper"],
            }
        point = np.clip(preds["point"], 0, None)
        lower = np.clip(np.minimum(preds["lower"], preds["point"]), 0, None)
        upper = np.clip(np.maximum(preds["upper"], preds["point"]), point, None)
        return point, lower, upper

    # -- introspection / persistence -------------------------------------------
    def feature_importance(self, top_n: int = 15) -> dict[str, float]:
        if self.backend != "xgboost":
            coefs = np.abs(self._models["point"].coef_)
            order = np.argsort(coefs)[::-1][:top_n]
            return {self.feature_columns[i]: float(coefs[i]) for i in order}
        booster = self._models["point"].get_booster()
        scores = booster.get_score(importance_type="gain")
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_n]
        total = sum(scores.values()) or 1.0
        return {k: round(v / total, 4) for k, v in ranked}

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(pickle.dumps(self))
        return path

    @staticmethod
    def load(path: Path) -> QuantileEnsembleModel:
        return pickle.loads(Path(path).read_bytes())
