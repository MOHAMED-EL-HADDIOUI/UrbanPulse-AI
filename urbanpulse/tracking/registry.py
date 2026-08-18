"""Model registry: JSON-backed versioned store with lifecycle stages.

Models are files under ``registry/models/<name>/<version>/model.pkl`` with
metadata in ``registry/registry.json``. Stages mirror MLflow semantics:
``None -> Staging -> Production -> Archived``. Exactly one version per model
name may be ``Production``; promoting a new version archives the previous one.
"""

from __future__ import annotations

import json
import pickle
import shutil
from datetime import UTC, datetime
from pathlib import Path

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

STAGES = ("None", "Staging", "Production", "Archived")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class ModelRegistry:
    def __init__(self, settings: Settings = default_settings):
        self.root = settings.registry_dir
        self.models_dir = self.root / "models"
        self.index_file = self.root / "registry.json"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        if not self.index_file.exists():
            self.index_file.write_text(json.dumps({"models": {}}, indent=2), encoding="utf-8")

    # -- low-level --------------------------------------------------------------
    def _index(self) -> dict:
        return json.loads(self.index_file.read_text(encoding="utf-8"))

    def _save(self, index: dict) -> None:
        self.index_file.write_text(json.dumps(index, indent=2, default=str), encoding="utf-8")

    # -- registration -------------------------------------------------------------
    def register_model(
        self,
        name: str,
        model: object,
        *,
        metrics: dict,
        params: dict,
        lineage: dict,
    ) -> dict:
        """Persist a model object as the next version in ``None`` stage."""
        index = self._index()
        versions = index["models"].setdefault(name, [])
        version = max((v["version"] for v in versions), default=0) + 1
        vdir = self.models_dir / name / f"v{version}"
        vdir.mkdir(parents=True, exist_ok=True)
        artifact = vdir / "model.pkl"
        artifact.write_bytes(pickle.dumps(model))
        entry = {
            "version": version,
            "stage": "None",
            "registered_at_utc": _now(),
            "artifact_path": str(artifact.relative_to(self.root)),
            "metrics": metrics,
            "params": params,
            "lineage": lineage,
        }
        versions.append(entry)
        self._save(index)
        return entry

    # -- stage transitions ---------------------------------------------------------
    def transition(self, name: str, version: int, stage: str) -> dict:
        if stage not in STAGES:
            raise ValueError(f"Unknown stage {stage!r}; expected one of {STAGES}")
        index = self._index()
        versions = index["models"].get(name, [])
        target = next((v for v in versions if v["version"] == version), None)
        if target is None:
            raise KeyError(f"{name} v{version} not registered")
        if stage == "Production":
            for v in versions:
                if v["stage"] == "Production":
                    v["stage"] = "Archived"
        target["stage"] = stage
        target["last_transition_utc"] = _now()
        self._save(index)
        return target

    # -- lookup ---------------------------------------------------------------------
    def get(self, name: str, stage: str = "Production") -> dict | None:
        versions = self._index()["models"].get(name, [])
        return next((v for v in versions if v["stage"] == stage), None)

    def load(self, name: str, stage: str = "Production") -> object | None:
        entry = self.get(name, stage)
        if entry is None:
            return None
        return pickle.loads((self.root / entry["artifact_path"]).read_bytes())

    def list_models(self) -> dict[str, list[dict]]:
        return self._index()["models"]

    def delete(self, name: str, version: int) -> None:
        index = self._index()
        versions = index["models"].get(name, [])
        entry = next((v for v in versions if v["version"] == version), None)
        if entry is None:
            return
        shutil.rmtree(self.root / Path(entry["artifact_path"]).parent, ignore_errors=True)
        index["models"][name] = [v for v in versions if v["version"] != version]
        self._save(index)
