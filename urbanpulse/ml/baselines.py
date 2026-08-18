"""Simple, explainable forecasting baselines.

All baselines share one interface so they slot into the same evaluation loop
as the gradient-boosting model:

- ``fit(train_df, feature_columns, label_col)`` - learn whatever state is needed
- ``predict(df)`` - return ``(point, lower, upper)`` arrays for ``df`` rows

Baselines are deliberately leakage-safe: they only read lag/rolling columns
produced by :mod:`urbanpulse.features` (which end >= 1h before the cutoff).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

_Z_SCORE = 1.96  # ~95% interval under a Gaussian residual assumption


class _Baseline:
    name = "baseline"

    def fit(self, train_df: pd.DataFrame, feature_columns: list[str], label_col: str):
        self._resid_std = 0.0
        return self

    def predict(self, df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        raise NotImplementedError

    # -- helpers -------------------------------------------------------------
    def _point_from(self, df: pd.DataFrame, col: str) -> np.ndarray:
        vals = pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)
        return np.nan_to_num(vals, nan=0.0)

    def _fit_residual_std(self, train_df: pd.DataFrame, label_col: str, col: str) -> None:
        actual = pd.to_numeric(train_df[label_col], errors="coerce")
        pred = pd.to_numeric(train_df.get(col), errors="coerce")
        resid = (actual - pred).dropna()
        self._resid_std = float(resid.std()) if len(resid) > 2 else 0.0

    def _interval(self, point: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        half = _Z_SCORE * self._resid_std
        return np.clip(point - half, 0, None), point + half


class PersistenceBaseline(_Baseline):
    """Next hour = this hour (lag_1h)."""

    name = "persistence"

    def fit(self, train_df, feature_columns, label_col):
        super().fit(train_df, feature_columns, label_col)
        self._fit_residual_std(train_df, label_col, "lag_1h")
        return self

    def predict(self, df):
        point = self._point_from(df, "lag_1h")
        lo, hi = self._interval(point)
        return point, lo, hi


class SeasonalNaiveBaseline(_Baseline):
    """Same hour yesterday (lag_24h); falls back to lag_1h when missing."""

    name = "seasonal_naive"

    def fit(self, train_df, feature_columns, label_col):
        super().fit(train_df, feature_columns, label_col)
        self._fit_residual_std(train_df, label_col, "lag_24h")
        return self

    def predict(self, df):
        s24 = pd.to_numeric(df.get("lag_24h"), errors="coerce")
        s1 = pd.to_numeric(df.get("lag_1h"), errors="coerce")
        point = np.nan_to_num(s24.fillna(s1).fillna(0.0).to_numpy(dtype=float))
        lo, hi = self._interval(point)
        return point, lo, hi


class RollingMeanBaseline(_Baseline):
    """Mean of the trailing 24h (ending 1h before cutoff)."""

    name = "rolling_mean_24h"

    def fit(self, train_df, feature_columns, label_col):
        super().fit(train_df, feature_columns, label_col)
        self._fit_residual_std(train_df, label_col, "roll_24h_mean")
        return self

    def predict(self, df):
        point = self._point_from(df, "roll_24h_mean")
        lo, hi = self._interval(point)
        return point, lo, hi


class LinearTrendBaseline(_Baseline):
    """Per-zone linear trend fitted on training timestamps (clipped >= 0)."""

    name = "linear_trend"

    def fit(self, train_df, feature_columns, label_col):
        super().fit(train_df, feature_columns, label_col)
        self._origin = pd.to_datetime(train_df["window_start_utc"], utc=True).min()
        t = (
            pd.to_datetime(train_df["window_start_utc"], utc=True) - self._origin
        ).dt.total_seconds().to_numpy() / 3600.0
        y = pd.to_numeric(train_df[label_col], errors="coerce").to_numpy(dtype=float)
        ok = np.isfinite(t) & np.isfinite(y)
        self._slopes: dict[str, tuple[float, float]] = {}
        z = train_df["zone_id"].to_numpy()
        for zid in np.unique(z[ok]):
            m = ok & (z == zid)
            if m.sum() < 3:
                continue
            slope, intercept = np.polyfit(t[m], y[m], 1)
            self._slopes[str(zid)] = (float(slope), float(intercept))
        pred = self.predict(train_df)[0]
        resid = y[ok] - pred[ok]
        self._resid_std = float(np.std(resid)) if len(resid) > 2 else 0.0
        return self

    def predict(self, df):
        t = (
            pd.to_datetime(df["window_start_utc"], utc=True) - self._origin
        ).dt.total_seconds().to_numpy() / 3600.0
        point = np.zeros(len(df))
        for i, zid in enumerate(df["zone_id"].to_numpy()):
            slope, intercept = self._slopes.get(str(zid), (0.0, 0.0))
            point[i] = intercept + slope * t[i]
        point = np.clip(point, 0, None)
        lo, hi = self._interval(point)
        return point, lo, hi


ALL_BASELINES = [
    PersistenceBaseline,
    SeasonalNaiveBaseline,
    RollingMeanBaseline,
    LinearTrendBaseline,
]
