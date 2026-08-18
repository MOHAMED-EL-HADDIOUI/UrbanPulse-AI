"""Model registry: versioning, stage transitions, single-production rule."""

from __future__ import annotations

import pytest

from urbanpulse.tracking.registry import ModelRegistry


def _reg(tmp_settings):
    return ModelRegistry(tmp_settings)


def test_register_increments_versions(tmp_settings):
    reg = _reg(tmp_settings)
    e1 = reg.register_model("m", object(), metrics={"mae": 1.0}, params={}, lineage={})
    e2 = reg.register_model("m", object(), metrics={"mae": 0.5}, params={}, lineage={})
    assert (e1["version"], e2["version"]) == (1, 2)
    assert e1["stage"] == "None"


def test_transition_and_load(tmp_settings):
    reg = _reg(tmp_settings)
    reg.register_model("m", {"sentinel": 42}, metrics={}, params={}, lineage={})
    reg.transition("m", 1, "Staging")
    assert reg.get("m", stage="Staging")["version"] == 1
    reg.transition("m", 1, "Production")
    loaded = reg.load("m")
    assert loaded == {"sentinel": 42}
    assert reg.load("m", stage="Staging") is None


def test_promoting_new_version_archives_previous(tmp_settings):
    reg = _reg(tmp_settings)
    reg.register_model("m", "v1obj", metrics={}, params={}, lineage={})
    reg.register_model("m", "v2obj", metrics={}, params={}, lineage={})
    reg.transition("m", 1, "Production")
    reg.transition("m", 2, "Production")
    versions = reg.list_models()["m"]
    stages = {v["version"]: v["stage"] for v in versions}
    assert stages[1] == "Archived"
    assert stages[2] == "Production"
    # exactly one Production
    assert sum(1 for s in stages.values() if s == "Production") == 1


def test_invalid_stage_raises(tmp_settings):
    reg = _reg(tmp_settings)
    reg.register_model("m", object(), metrics={}, params={}, lineage={})
    with pytest.raises(ValueError):
        reg.transition("m", 1, "Bogus")
    with pytest.raises(KeyError):
        reg.transition("m", 99, "Staging")


def test_delete_removes_version(tmp_settings):
    reg = _reg(tmp_settings)
    reg.register_model("m", object(), metrics={}, params={}, lineage={})
    reg.delete("m", 1)
    assert reg.list_models()["m"] == []
    assert reg.load("m", stage="None") is None


def test_experiment_tracker_roundtrip(tmp_settings):
    from urbanpulse.tracking.experiments import ExperimentTracker

    t = ExperimentTracker(tmp_settings, experiment="unit")
    run_id = t.start_run("r", params={"a": 1})
    t.log_metrics({"mae": 0.5, "nested": {"x": 1.5}})
    rec = t.end_run("FINISHED")
    assert rec["status"] == "FINISHED"
    assert rec["metrics"]["nested.x"] == 1.5
    runs = t.list_runs()
    assert runs[0]["run_id"] == run_id
    assert t.best_run("mae")["run_id"] == run_id
