"""End-to-end offline flow: pipeline -> features -> anomaly -> stream -> copilot.

Runs the full platform against an isolated temp data dir with synthetic data
(seed 42, shortened window). No network, no external services.
"""

from __future__ import annotations

import pytest

from urbanpulse.anomaly.alerts import AlertEngine
from urbanpulse.anomaly.detector import AnomalyDetector
from urbanpulse.data import lakehouse, pipeline
from urbanpulse.decision.engine import DecisionEngine
from urbanpulse.features.builder import build_training_dataset
from urbanpulse.llm.copilot import Copilot
from urbanpulse.settings import Settings
from urbanpulse.stream.broker import InMemoryBroker
from urbanpulse.stream.processor import StreamProcessor
from urbanpulse.stream.replayer import HistoricalReplayer

pytestmark = pytest.mark.e2e


@pytest.fixture(scope="module")
def flow_settings(tmp_path_factory) -> Settings:
    s = Settings(data_dir=tmp_path_factory.mktemp("e2e") / "updata", synth_days=7)
    s.ensure_dirs()
    return s


def test_1_pipeline_runs_offline(flow_settings):
    manifest = pipeline.run(flow_settings, force_synthetic=True)
    assert manifest["sources"]["mobility"] == "synthetic_tlc"
    assert manifest["sources"]["air_quality"] == "synthetic_openaq"
    for table in ("mobility_raw", "air_quality_raw", "zone_hour_gold"):
        assert manifest["quality"][table]["ok"] is True
    assert (flow_settings.manifests_dir / "extraction_manifest.json").exists()
    assert (flow_settings.manifests_dir / "injected_events.json").exists()


def test_2_gold_table_shape(flow_settings):
    gold = lakehouse.read_table(flow_settings.gold_dir, "zone_hour_features_base")
    assert len(gold) == 56 * 24 * 7
    assert gold["pm25_mean"].notna().all()
    assert gold.duplicated(subset=["zone_id", "window_start_utc"]).sum() == 0
    for col in ("trip_count", "pm25_mean", "event_count"):
        assert col in gold.columns


def test_3_features_built_from_gold(flow_settings):
    fs = build_training_dataset(flow_settings, write=True)
    gold = lakehouse.read_table(flow_settings.gold_dir, "zone_hour_features_base")
    assert fs.meta["rows"] == len(gold)
    assert fs.meta["zones"] == 56
    for label in ("y_h1", "y_h3", "y_h6"):
        assert label in fs.data.columns
    served = lakehouse.read_table(flow_settings.serving_dir, "zone_hour_features_labeled")
    assert len(served) == len(gold)


def test_4_detector_and_alerts_on_pipeline_output(flow_settings):
    fs = build_training_dataset(flow_settings, write=False)
    det = AnomalyDetector(flow_settings).fit(fs.data, fs.feature_columns)
    scored = det.score(fs.data)
    assert (scored["anomaly_score"] >= 0).all() and (scored["anomaly_score"] <= 1).all()
    alerts = AlertEngine(flow_settings).to_alerts(scored)
    expected_cols = {
        "alert_id",
        "zone_id",
        "start_utc",
        "end_utc",
        "peak_score",
        "severity",
        "reason",
    }
    assert expected_cols <= set(alerts.columns)
    n_new = AlertEngine(flow_settings).persist(alerts)
    assert n_new == len(alerts)  # fresh store -> everything new
    # ground-truth evaluation available in synthetic mode
    gt = AlertEngine(flow_settings).evaluate_against_ground_truth(alerts)
    assert gt["available"] is True and gt["n_events"] == 15


def test_5_stream_replay_and_processor(flow_settings):
    broker = InMemoryBroker()
    published = HistoricalReplayer(broker, flow_settings).replay(hours=2)
    assert published == 56 * 2
    processor = StreamProcessor(broker, flow_settings)
    stats = processor.consume_batch(max_messages=1000)
    assert stats["consumed"] == published
    assert stats["dead_letter"] == 0
    # second drain: nothing left
    assert processor.consume_batch()["consumed"] == 0


def test_6_copilot_abstains_without_grounding(flow_settings):
    copilot = Copilot(flow_settings)  # no knowledge corpus in temp dir
    out = copilot.ask("What is the current air quality situation in the city?")
    assert out["allowed"] is True
    assert "could not find" in out["answer"].lower()
    assert out["citations"] == []


def test_7_decision_engine_on_alerts(flow_settings):
    alerts = [
        {
            "alert_id": "AL-TZ-229-202605011200",
            "zone_id": "TZ-229",
            "severity": "critical",
            "reason": "trip volume spike: observed 1200 vs expected 400 (z=6.0)",
        }
    ]
    plans = DecisionEngine().recommend(alerts)
    assert len(plans) == 1
    plan = plans[0]
    assert plan["anomaly_kind"] == "mobility_spike"
    assert plan["recommendations"]
    assert all(
        r["effectiveness"] >= plan["constraints"]["min_effectiveness"]
        for r in plan["recommendations"]
    )
