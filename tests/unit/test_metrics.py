"""Forecast metrics: definitions and edge cases."""

from __future__ import annotations

import numpy as np

from urbanpulse.ml.metrics import (
    interval_coverage,
    mae,
    pinball_loss,
    rmse,
    skill_vs_baseline,
    smape,
    summarize,
)


def test_mae_rmse():
    y = np.array([1.0, 2.0, 3.0])
    p = np.array([2.0, 2.0, 5.0])
    assert mae(y, p) == (1 + 0 + 2) / 3
    assert np.isclose(rmse(y, p), np.sqrt((1 + 0 + 4) / 3))


def test_smape_zero_zero():
    assert smape(np.array([0.0]), np.array([0.0])) == 0.0


def test_smape_bounds():
    y = np.array([1.0, 2.0])
    assert 0.0 <= smape(y, np.zeros(2)) <= 2.0


def test_interval_coverage():
    y = np.array([1.0, 5.0, 10.0])
    lo = np.array([0.0, 6.0, 0.0])
    hi = np.array([2.0, 8.0, 20.0])
    assert interval_coverage(y, lo, hi) == 2 / 3


def test_pinball_loss_matches_quantile_semantics():
    # under-prediction at q=0.9 costs more than over-prediction
    y = np.array([10.0])
    under = pinball_loss(y, np.array([8.0]), 0.9)
    over = pinball_loss(y, np.array([12.0]), 0.9)
    assert np.isclose(under, 0.9 * 2)
    assert np.isclose(over, 0.1 * 2)


def test_skill_positive_when_beating_baseline():
    y = np.array([10.0, 10.0])
    assert skill_vs_baseline(y, np.array([11.0, 9.0]), np.array([15.0, 5.0])) > 0
    # identical to baseline -> skill 0
    assert skill_vs_baseline(y, np.array([11.0, 9.0]), np.array([11.0, 9.0])) == 0.0


def test_summarize_keys():
    s = summarize(
        np.array([1.0, 2.0]),
        np.array([1.0, 2.0]),
        np.array([0.0, 0.0]),
        np.array([2.0, 3.0]),
        np.array([1.0, 2.0]),
    )
    assert set(s) == {"mae", "rmse", "smape", "interval_coverage", "skill_vs_baseline_mae", "n"}
    assert s["mae"] == 0.0 and s["n"] == 2
