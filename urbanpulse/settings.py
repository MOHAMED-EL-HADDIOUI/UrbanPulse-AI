"""Configuration handling for UrbanPulse AI.

Settings come from three layers (highest priority first):

1. Environment variables (``URBANPULSE_*`` / named keys, see ``.env.example``)
2. ``.env`` file in the project root (loaded if present)
3. ``configs/development.yaml`` defaults compiled into this module

Everything degrades gracefully: with no env file and no external services the
platform runs fully offline on synthetic data with an in-memory broker and a
local JSONL experiment store.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _load_env_file(path: Path) -> None:
    """Minimal .env loader (KEY=VALUE lines, # comments). Avoids a dependency."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_env_file(PROJECT_ROOT / ".env")


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def _env_int(key: str, default: int) -> int:
    try:
        return int(_env(key, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings shared across the platform."""

    # --- project / spatial -------------------------------------------------
    city: str = "new_york"
    timezone: str = "America/New_York"
    data_dir: Path = PROJECT_ROOT / "data"

    # --- synthetic data ----------------------------------------------------
    synth_start: date = date(2026, 5, 1)
    synth_days: int = 45
    synth_seed: int = 42

    # --- models --------------------------------------------------------------
    horizons_minutes: tuple[int, ...] = (60, 180, 360)
    training_window_days: int = 30
    validation_window_days: int = 5
    anomaly_alert_threshold: float = 0.80
    anomaly_contamination: float = 0.02

    # --- real sources (optional; empty means offline) -----------------------
    tlc_parquet_base_url: str = ""
    openaq_base_url: str = ""
    openaq_api_key: str = ""

    # --- copilot -----------------------------------------------------------
    copilot_provider: str = "rule"
    openai_api_key: str = ""
    openai_base_url: str = ""
    copilot_model: str = ""

    # --- optional infrastructure --------------------------------------------
    kafka_bootstrap_servers: str = ""
    mlflow_tracking_uri: str = ""

    # --- services ----------------------------------------------------------
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    log_level: str = "INFO"
    cors_origins: str = ""

    # derived paths ----------------------------------------------------------
    extra: dict = field(default_factory=dict)

    # -- lakehouse layout -----------------------------------------------------
    @property
    def bronze_dir(self) -> Path:
        return self.data_dir / "lakehouse" / "bronze"

    @property
    def silver_dir(self) -> Path:
        return self.data_dir / "lakehouse" / "silver"

    @property
    def gold_dir(self) -> Path:
        return self.data_dir / "lakehouse" / "gold"

    @property
    def serving_dir(self) -> Path:
        return self.data_dir / "serving"

    @property
    def manifests_dir(self) -> Path:
        return self.data_dir / "manifests"

    @property
    def tracking_dir(self) -> Path:
        return self.data_dir / "ml_artifacts"

    @property
    def registry_dir(self) -> Path:
        return self.tracking_dir / "registry"

    @property
    def runs_dir(self) -> Path:
        return self.tracking_dir / "runs"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def vector_dir(self) -> Path:
        return self.data_dir / "vector_index"

    def ensure_dirs(self) -> None:
        for p in (
            self.data_dir,
            self.bronze_dir,
            self.silver_dir,
            self.gold_dir,
            self.serving_dir,
            self.manifests_dir,
            self.tracking_dir,
            self.registry_dir,
            self.runs_dir,
            self.reports_dir,
            self.vector_dir,
        ):
            p.mkdir(parents=True, exist_ok=True)


def _yaml_defaults() -> dict:
    cfg_path = PROJECT_ROOT / "configs" / "development.yaml"
    if cfg_path.exists():
        return yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return {}


def load_settings() -> Settings:
    cfg = _yaml_defaults()
    proj = cfg.get("project", {})
    synth = cfg.get("synthetic", {})
    models = cfg.get("models", {})
    fcfg = models.get("forecasting", {})
    acfg = models.get("anomaly", {})
    return Settings(
        city=_env("URBANPULSE_CITY", proj.get("city", "new_york")),
        timezone=_env("URBANPULSE_TIMEZONE", proj.get("timezone", "America/New_York")),
        data_dir=Path(_env("URBANPULSE_DATA_DIR", str(PROJECT_ROOT / "data"))).resolve(),
        synth_start=date.fromisoformat(
            _env("URBANPULSE_SYNTH_START", synth.get("start", "2026-05-01"))
        ),
        synth_days=_env_int("URBANPULSE_SYNTH_DAYS", int(synth.get("days", 45))),
        synth_seed=_env_int("URBANPULSE_SYNTH_SEED", int(synth.get("seed", 42))),
        horizons_minutes=tuple(int(x) for x in fcfg.get("horizons_minutes", [60, 180, 360])),
        training_window_days=int(fcfg.get("training_window_days", 30)),
        validation_window_days=int(fcfg.get("validation_window_days", 5)),
        anomaly_alert_threshold=float(acfg.get("alert_threshold", 0.80)),
        anomaly_contamination=float(acfg.get("contamination", 0.02)),
        tlc_parquet_base_url=_env("TLC_PARQUET_BASE_URL", ""),
        openaq_base_url=_env("OPENAQ_BASE_URL", ""),
        openaq_api_key=_env("OPENAQ_API_KEY", ""),
        copilot_provider=_env("COPILOT_PROVIDER", "rule"),
        openai_api_key=_env("OPENAI_API_KEY", ""),
        openai_base_url=_env("OPENAI_BASE_URL", ""),
        copilot_model=_env("COPILOT_MODEL", ""),
        kafka_bootstrap_servers=_env("KAFKA_BOOTSTRAP_SERVERS", ""),
        mlflow_tracking_uri=_env("MLFLOW_TRACKING_URI", ""),
        api_host=_env("API_HOST", "127.0.0.1"),
        api_port=_env_int("API_PORT", 8000),
        log_level=_env("LOG_LEVEL", "INFO"),
        cors_origins=_env("CORS_ORIGINS", ""),
        extra=cfg,
    )


settings = load_settings()
settings.ensure_dirs()
