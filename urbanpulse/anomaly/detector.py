"""Layered anomaly detection: robust statistical rules + Isolation Forest.

Two complementary layers produce one calibrated score per zone-hour:

1. **Statistical layer** - robust z-score of the observation against its
   seasonal expectation (same hour yesterday, falling back to trailing 24h
   mean), using per-zone residual scale fitted on training data. Catches
   spikes and collapses with a clear, explainable reason.
2. **Isolation-Forest layer** - unsupervised multivariate outlier scoring on
   the numeric feature vector. Catches unusual *combinations* (e.g. low trips
   while PM2.5 is high) the univariate layer can miss.

The combined score in [0, 1] feeds the alert engine (see ``alerts.py``).
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.anomaly")

TARGET_COL = "trip_count"


class AnomalyDetector:
    """Fit on the training split, then score any zone-hour batch."""

    def __init__(self, settings: Settings = default_settings):
        self.contamination = settings.anomaly_contamination
        self._iforest: IsolationForest | None = None
        self._imputer: SimpleImputer | None = None
        self._zone_scale: dict[str, float] = {}
        self._global_scale: float = 1.0
        self.feature_columns: list[str] = []

    # -- expected value + residual scale --------------------------------------
    @staticmethod
    def _expected(df: pd.DataFrame) -> pd.Series:
        seasonal = pd.to_numeric(df.get("lag_24h"), errors="coerce")
        rolling = pd.to_numeric(df.get("roll_24h_mean"), errors="coerce")
        return seasonal.fillna(rolling).fillna(0.0)

    # -- training -----------------------------------------------------------------
    def fit(self, train_df: pd.DataFrame, feature_columns: list[str]) -> AnomalyDetector:
        self.feature_columns = list(feature_columns)
        y = pd.to_numeric(train_df[TARGET_COL], errors="coerce")
        expected = self._expected(train_df)
        resid = (y - expected).dropna()

        by_zone = resid.groupby(train_df.loc[resid.index, "zone_id"])
        self._zone_scale = {str(z): float(max(np.std(vals), 1.0)) for z, vals in by_zone}
        self._global_scale = float(max(np.std(resid), 1.0))

        X = train_df[self.feature_columns].astype("float64")
        self._imputer = SimpleImputer(strategy="median").fit(X)
        self._iforest = IsolationForest(
            n_estimators=200,
            contamination=self.contamination,
            random_state=42,
            n_jobs=-1,
        ).fit(self._imputer.transform(X))
        log.info(
            "AnomalyDetector fitted on %d rows (%d zones)",
            len(train_df),
            train_df["zone_id"].nunique(),
        )
        return self

    # -- scoring --------------------------------------------------------------------
    def _zscore(self, df: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
        """Per-zone robust z of observation vs seasonal expectation."""
        y = pd.to_numeric(df[TARGET_COL], errors="coerce").to_numpy(dtype=float)
        expected = self._expected(df).to_numpy(dtype=float)
        scales = np.array([self._zone_scale.get(str(z), self._global_scale) for z in df["zone_id"]])
        z = np.where(scales > 0, np.abs(y - expected) / scales, 0.0)
        reasons = []
        for i in range(len(df)):
            if z[i] >= 3:
                direction = "spike" if y[i] > expected[i] else "collapse"
                reasons.append(
                    f"trip volume {direction}: observed {y[i]:.0f} vs expected "
                    f"{expected[i]:.0f} (z={z[i]:.1f})"
                )
            else:
                reasons.append("")
        return z, reasons

    def _iforest_score(self, df: pd.DataFrame) -> np.ndarray:
        X = self._imputer.transform(df[self.feature_columns].astype("float64"))
        raw = -self._iforest.score_samples(X)  # higher = more anomalous
        # map to [0,1] with a soft squash centred on the training-time offset
        offset = getattr(self._iforest, "offset_", 0.0)
        shifted = raw + offset  # >0 means "more anomalous than threshold"
        return 1.0 / (1.0 + np.exp(-6.0 * shifted))

    @staticmethod
    def _stat_score(z: np.ndarray) -> np.ndarray:
        """Map the robust z to a [0, 1] statistical layer score.

        Saturates to 1 for large deviations so that an unambiguous spike
        (z >> 3) can reach the alert line on the statistical evidence alone.
        z = 3 maps to ~0.63, z = 5 to ~0.81, z = 8 to ~0.93.
        """
        return 1.0 - np.exp(-z / 3.0)

    def score(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return ``df`` + anomaly columns (score, statistical z, reasons)."""
        z, stat_reasons = self._zscore(df)
        iso = self._iforest_score(df)
        stat = self._stat_score(z)
        # Either layer may fire on its own: a clear univariate spike (high z)
        # or an unusual multivariate combination (high iso) is enough to cross
        # the alert threshold without the other layer's agreement. The combined
        # score is therefore the max of the two calibrated layer scores.
        score = np.clip(np.maximum(stat, iso), 0, 1)
        out = df.copy()
        out["anomaly_z"] = z
        out["anomaly_score"] = score
        out["anomaly_reason"] = stat_reasons
        out["iso_forest_score"] = iso
        return out
