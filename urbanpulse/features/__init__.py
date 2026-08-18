"""Feature engineering: leakage-safe temporal, spatial, and cross-domain features."""

from urbanpulse.features.builder import (
    FEATURE_COLUMNS,
    LABEL_COLUMNS,
    FeatureSet,
    build_training_dataset,
    split_time_based,
)
from urbanpulse.features.spatial import add_spatial_features
from urbanpulse.features.temporal import HORIZON_MINUTES, add_temporal_features

__all__ = [
    "FEATURE_COLUMNS",
    "LABEL_COLUMNS",
    "FeatureSet",
    "build_training_dataset",
    "split_time_based",
    "add_spatial_features",
    "add_temporal_features",
    "HORIZON_MINUTES",
]
