"""Experiment tracking: append-only JSONL run store (offline-first).

Each run is one JSON object appended to ``runs/runs.jsonl`` and kept as a
pretty-printed ``runs/<run_id>.json``. When ``MLFLOW_TRACKING_URI`` is set the
same metrics are mirrored to MLflow via ``mlflow.log_*`` if the client is
installed; the local store is always written (single source of truth).
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.tracking")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class ExperimentTracker:
    def __init__(self, settings: Settings = default_settings, experiment: str = "default"):
        self.settings = settings
        self.experiment = experiment
        self.runs_dir = settings.runs_dir / experiment
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self._runs_file = self.runs_dir / "runs.jsonl"

    # -- run lifecycle ---------------------------------------------------------
    def start_run(self, run_name: str, params: dict | None = None) -> str:
        run_id = f"{run_name}-{datetime.now(UTC):%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
        self._current = {
            "run_id": run_id,
            "run_name": run_name,
            "experiment": self.experiment,
            "started_at_utc": _now(),
            "params": params or {},
            "metrics": {},
            "artifacts": [],
            "status": "RUNNING",
        }
        return run_id

    def log_metrics(self, metrics: dict, step: int | None = None) -> None:
        flat = {}
        for k, v in (metrics or {}).items():
            if isinstance(v, dict):
                for kk, vv in v.items():
                    flat[f"{k}.{kk}"] = vv
            else:
                flat[k] = v
        if step is not None:
            flat = {f"{k}@{step}": v for k, v in flat.items()}
        self._current["metrics"].update(
            {k: v for k, v in flat.items() if isinstance(v, (int, float)) or v is None}
        )

    def log_artifact(self, path: str | Path) -> None:
        self._current["artifacts"].append(str(path))

    def end_run(self, status: str = "FINISHED") -> dict:
        self._current["ended_at_utc"] = _now()
        self._current["status"] = status
        record = self._current
        with self._runs_file.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")
        (self.runs_dir / f"{record['run_id']}.json").write_text(
            json.dumps(record, indent=2, default=str), encoding="utf-8"
        )
        self._mirror_to_mlflow(record)
        self._current = None
        return record

    # -- queries ----------------------------------------------------------------
    def list_runs(self, limit: int = 20) -> list[dict]:
        if not self._runs_file.exists():
            return []
        lines = self._runs_file.read_text(encoding="utf-8").strip().splitlines()
        return [json.loads(line) for line in lines[-limit:]][::-1]

    def best_run(self, metric: str, mode: str = "min") -> dict | None:
        runs = [
            r for r in self.list_runs(limit=10_000) if r.get("metrics", {}).get(metric) is not None
        ]
        if not runs:
            return None

        def metric_value(run: dict) -> float:
            return run["metrics"][metric]

        return min(runs, key=metric_value) if mode == "min" else max(runs, key=metric_value)

    # -- optional MLflow mirror -----------------------------------------------
    def _mirror_to_mlflow(self, record: dict) -> None:
        if not self.settings.mlflow_tracking_uri:
            return
        try:
            import mlflow

            mlflow.set_tracking_uri(self.settings.mlflow_tracking_uri)
            mlflow.set_experiment(record["experiment"])
            with mlflow.start_run(run_name=record["run_name"]):
                mlflow.log_params(record.get("params", {}))
                mlflow.log_metrics(record.get("metrics", {}))
        except Exception as exc:  # pragma: no cover - optional integration
            log.warning("MLflow mirror skipped: %s", exc)
