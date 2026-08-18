"""One-call training pipeline: models + anomaly detector + registry + drift.

``run_training_pipeline`` is the entry point used by ``scripts/train_models.py``:

1. build features/labels, split chronologically;
2. train + evaluate baselines and the quantile ensemble per horizon;
3. register the ensemble per horizon in the model registry, log the run to the
   experiment tracker (and MLflow when configured);
4. fit the anomaly detector on train, score test, emit + persist alerts, and
   evaluate them against labeled injected events;
5. score feature drift between train and test.
"""

from __future__ import annotations

import logging

from urbanpulse.anomaly.alerts import AlertEngine
from urbanpulse.anomaly.detector import AnomalyDetector
from urbanpulse.features.builder import build_training_dataset, split_time_based
from urbanpulse.ml.quantile import QuantileEnsembleModel
from urbanpulse.ml.training import train_and_evaluate
from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings
from urbanpulse.tracking.drift import monitor_drift
from urbanpulse.tracking.experiments import ExperimentTracker
from urbanpulse.tracking.registry import ModelRegistry

log = logging.getLogger("urbanpulse.orchestrator")


def run_training_pipeline(settings: Settings = default_settings) -> dict:
    report = train_and_evaluate(settings)
    tracker = ExperimentTracker(settings, experiment="forecasting")
    registry = ModelRegistry(settings)

    # --- register models + log the run -------------------------------------
    run_id = tracker.start_run(
        "train_forecasts",
        params={
            "backend": report["backend"],
            "horizons_minutes": list(settings.horizons_minutes),
            "training_window_days": settings.training_window_days,
            "validation_window_days": settings.validation_window_days,
            "seed": settings.synth_seed,
        },
    )
    models: dict[str, QuantileEnsembleModel] = report.pop("models", {})
    for label, model in models.items():
        metrics = report["horizons"][label]["model"]
        tracker.log_metrics({f"{label}.{k}": v for k, v in metrics.items()})
        entry = registry.register_model(
            f"forecast_{label}",
            model,
            metrics={k: v for k, v in metrics.items() if k != "n"},
            params={"backend": report["backend"], "horizon": label},
            lineage={"run_id": run_id, "data_period": report.get("period", {})},
        )
        registry.transition(f"forecast_{label}", entry["version"], "Staging")
        log.info("Registered forecast_%s v%d (staging)", label, entry["version"])
    tracker.end_run("FINISHED")

    # --- anomaly detection on the test window --------------------------------
    fs = build_training_dataset(settings, write=False)
    train, _, test = split_time_based(fs.data, settings, label_col="y_h1")
    detector = AnomalyDetector(settings).fit(train, fs.feature_columns)
    scored = detector.score(test)
    alerts = AlertEngine(settings).to_alerts(scored)
    n_new = AlertEngine(settings).persist(alerts)
    gt_eval = AlertEngine(settings).evaluate_against_ground_truth(alerts)
    log.info(
        "Anomaly pass: %d alerts on test window (%d new), ground truth: %s",
        len(alerts),
        n_new,
        gt_eval,
    )

    # --- drift between train and test ------------------------------------------
    drift = monitor_drift(train, test, fs.feature_columns, settings)

    return {
        "run_id": run_id,
        "backend": report["backend"],
        "horizons": report["horizons"],
        "alerts": {"total": len(alerts), "new_persisted": n_new, "ground_truth": gt_eval},
        "drift": {"n_drifted": drift["n_drifted"], "features": drift["drifted_features"]},
    }
