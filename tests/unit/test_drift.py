"""PSI drift monitoring: classification, degenerate inputs, report file."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from urbanpulse.tracking.drift import monitor_drift, psi


def test_psi_identical_is_near_zero():
    rng = np.random.default_rng(0)
    s = pd.Series(rng.normal(0, 1, 2000))
    assert psi(s, s) < 0.01


def test_psi_shifted_distribution_is_large():
    rng = np.random.default_rng(0)
    ref = pd.Series(rng.normal(0, 1, 2000))
    cur = pd.Series(rng.normal(5, 1, 2000))
    assert psi(ref, cur) > 0.25


def test_psi_degenerate_inputs():
    assert psi(pd.Series([1.0]), pd.Series([2.0])) == 0.0  # too short
    assert psi(pd.Series([5.0] * 10), pd.Series(np.arange(10.0))) == 0.0  # constant ref


def test_monitor_drift_classifies_and_writes(tmp_settings):
    rng = np.random.default_rng(1)
    n = 1500
    ref = pd.DataFrame(
        {
            "stable_feat": rng.normal(0, 1, n),
            "drifted_feat": rng.normal(0, 1, n),
        }
    )
    cur = pd.DataFrame(
        {
            "stable_feat": rng.normal(0.05, 1.05, n),
            "drifted_feat": rng.normal(6, 1, n),
        }
    )
    report = monitor_drift(
        ref, cur, ["stable_feat", "drifted_feat", "missing_feat"], settings=tmp_settings
    )
    assert report["n_features"] == 2  # missing_feat skipped
    assert "drifted_feat" in report["drifted_features"]
    assert "stable_feat" not in report["drifted_features"]
    statuses = {r["feature"]: r["status"] for r in report["features"]}
    assert statuses["drifted_feat"] == "drift"
    assert statuses["stable_feat"] == "stable"

    out = json.loads((tmp_settings.reports_dir / "drift_report.json").read_text(encoding="utf-8"))
    assert out["n_drifted"] == report["n_drifted"]
