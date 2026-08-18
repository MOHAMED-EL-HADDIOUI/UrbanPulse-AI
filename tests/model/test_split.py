"""Chronological split: no overlap, correct window sizes, label dropping."""

from __future__ import annotations

import pandas as pd

from tests.conftest import make_zone_hours
from urbanpulse.features.builder import split_time_based


def _labeled():
    d = make_zone_hours(["TZ-001", "TZ-002", "TZ-003", "TZ-004"], days=45, seed=13)
    d = d.sort_values(["zone_id", "window_start_utc"]).reset_index(drop=True)
    d["y_h1"] = d.groupby("zone_id")["trip_count"].shift(-1)
    return d


def test_split_is_chronological(tmp_settings):
    train, val, test = split_time_based(_labeled(), tmp_settings, label_col="y_h1")
    for part in (train, val, test):
        assert not part.empty
    assert train["window_start_utc"].max() <= val["window_start_utc"].min()
    assert val["window_start_utc"].max() <= test["window_start_utc"].min()


def test_split_window_sizes(tmp_settings):
    train, val, test = split_time_based(_labeled(), tmp_settings, label_col="y_h1")
    # ~30d train / ~5d val / ~5d test per zone. Boundaries are inclusive on both
    # ends, so a window may carry one extra hour; the label shift drops the last.
    n_zones = 4
    day = 24
    assert 28 * day * n_zones < len(train) <= 31 * day * n_zones
    assert 4 * day * n_zones <= len(val) <= 6 * day * n_zones
    assert 4 * day * n_zones <= len(test) <= 6 * day * n_zones


def test_split_drops_missing_labels(tmp_settings):
    d = _labeled()
    n_na = int(d["y_h1"].isna().sum())
    assert n_na > 0  # last hour per zone has no forward label
    train, val, test = split_time_based(d, tmp_settings, label_col="y_h1")
    # Rows older than the training window are also dropped by design; the
    # window spans training + 2*validation days back from the latest label.
    labeled = d.dropna(subset=["y_h1"])
    end = labeled["window_start_utc"].max()
    window_days = tmp_settings.training_window_days + 2 * tmp_settings.validation_window_days
    in_window = labeled[labeled["window_start_utc"] >= end - pd.Timedelta(days=window_days)]
    total = len(train) + len(val) + len(test)
    assert total == len(in_window)
    for part in (train, val, test):
        assert part["y_h1"].notna().all()


def test_all_rows_assigned_exactly_once(tmp_settings):
    d = _labeled().dropna(subset=["y_h1"])
    end = d["window_start_utc"].max()
    window_days = tmp_settings.training_window_days + 2 * tmp_settings.validation_window_days
    in_window = d[d["window_start_utc"] >= end - pd.Timedelta(days=window_days)]
    train, val, test = split_time_based(d, tmp_settings, label_col="y_h1")
    combined = pd.concat([train, val, test])
    assert len(combined) == len(in_window)
    assert combined.duplicated(subset=["zone_id", "window_start_utc"]).sum() == 0
