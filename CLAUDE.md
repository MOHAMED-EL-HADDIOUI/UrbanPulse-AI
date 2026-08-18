# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

UrbanPulse AI is a Python 3.11+ urban-intelligence platform: it ingests mobility,
air-quality, and service data, produces zone-level quantile forecasts with
calibrated uncertainty, detects anomalies, explains results through a grounded RAG
copilot, and recommends budget-constrained interventions via a decision engine —
all served by FastAPI with a static dashboard.

**Offline-by-default is the core invariant.** With no `.env` and no network, the
whole vertical slice runs on a deterministic synthetic generator (seed 42). Real
source adapters (NYC TLC, OpenAQ) are selected purely by whether their env vars
are set — same code paths, same contracts. Never break this: every new
ingestion path needs a synthetic fallback, and every optional infrastructure (Kafka,
MLflow, LLM endpoint, XGBoost) needs a local fallback that keeps the minimal
install working.

## Commands

```bash
pip install -e .                  # core deps (offline-safe)
pip install -e ".[dev,boosting]"  # + xgboost forecaster, pytest, ruff

python -m pytest                          # full suite (unit/data/model/contract/e2e)
python -m pytest -m "not e2e"             # skip the slow full-pipeline flow test
python -m pytest tests/model/test_split.py -k test_chronological  # single test
python -m pytest --ignore=tests/e2e       # equivalent to "not e2e"

make lint                                # ruff check + format --check

# Offline demo (each step independently re-runnable), in order:
python scripts/check_env.py              # probe deps + resolved data_dir
python scripts/run_pipeline.py           # ingest -> bronze -> silver -> gold
python scripts/run_features.py           # labeled zone-hour feature set
python scripts/train_models.py           # train, evaluate, register, anomaly pass
python scripts/build_knowledge_index.py  # copilot TF-IDF index
python scripts/serve.py --port 8000      # API + dashboard at http://127.0.0.1:8000
python scripts/smoke_check.py            # end-to-end health probe

make demo                               # pipeline -> features -> train -> knowledge -> serve
```

`ruff` config lives in `pyproject.toml` (line-length 100, `select E,F,I,UP,B,W`,
`ignore E501`). Lint uses `ruff format --check`, not black.

## Architecture

The data flows through a **medallion lakehouse** on local Parquet:
`bronze` (raw batches) → `silver` (cleaned/deduped) → `gold` (canonical
`zone_hour` fact table) → `serving` (model/API-ready tables). Every batch write
emits a JSON manifest with row counts, schema, and a sha256 checksum.

The vertical slice (see `docs/architecture.md` and `docs/decisions.md` for full
detail and rationale):

- **`settings.py`** — frozen `Settings` dataclass is the single config source.
  Priority: env vars > `.env` > `configs/development.yaml`. All derived paths
  (lakehouse levels, serving, manifests, artifacts, reports, vector index) hang off
  one `data_dir`. A module-level `settings` singleton runs at import; code/tests
  needing a custom root must construct `Settings(data_dir=...)` explicitly.
- **`data/`** — ingestion adapters (`tlc.py`, `openaq.py`) + `synthetic.py`
  fallback (45 days, diurnal/weekly seasonality, 15 labeled injected anomalies),
  `quality.py` gates, `lakehouse.py`, `pipeline.py`.
- **`features/`** — leakage-safe engineering (`temporal.py`, `spatial.py`,
  `builder.py`): lags ≥1h, rolling windows end 1h before cutoff, forward-shift
  labels `y_h1/h3/h6`, chronological train/val/test split. Emits a fixed
  38-column `FEATURE_COLUMNS` set. Enforced by `test_leakage.py` as a hard
  constraint, not convention.
- **`ml/`** — `quantile.py` (`QuantileEnsembleModel`: XGBoost 5th/50th/95th
  percentiles, ridge+residual-quantile fallback), `baselines.py`, `metrics.py`,
  `training.py`, `orchestrate.py`. XGBoost's quantile objective was renamed
  `reg:quantileerror` in v3; `quantile.py` detects the major version.
- **`anomaly/`** — `detector.py` (Isolation Forest + robust z-scores → [0,1]
  score), `alerts.py` (severity tiers, merge contiguous hours, persisted
  deduplicated store, ground-truth recall on the 15 injected events).
- **`stream/`** — `broker.py` (in-memory or Kafka via `make_broker` factory),
  `replayer.py`, `processor.py` (idempotent, dead-letter queue).
- **`decision/`** — constraint-satisfaction engine over a catalog (budget/quota/
  count), human-readable rationale. Recommendations only — never actions.
- **`llm/`** — `knowledge.py` (TF-IDF over `knowledge/`, cached + hash-invalidated),
  `guardrails.py`, `tools.py` (allowlisted read-only), `providers.py` (`rule`
  offline extractive default / OpenAI-compatible), `copilot.py` orchestrator.
- **`tracking/`** — `experiments.py` (JSONL store, MLflow mirror), `registry.py`
  (Staging→Production→Archived), `drift.py` (PSI).
- **`api/`** + `static/` — FastAPI app, dashboard at `/`, `/ws/alerts` WebSocket.
  Dependencies are injected through module-level `get_*()` lru_cache getters in
  `deps.py` so tests monkeypatch them to redirect storage.

## Zones / geography

`urbanpulse/zones/registry.py` holds 56 curated NYC TLC taxi zones identified as
`TZ-{location_id:03d}` with centroids and a neighbor graph (haversine, 1300 m
radius, 3-nearest fallback). Spatial features and citywide-alert propagation depend
on this graph.

## Testing

- Tests live under `tests/{unit,data,model,contract,e2e}` mirroring the
  data→model→API flow (D10 in `docs/decisions.md`).
- Filesystem-touching tests get an isolated `Settings` via the `tmp_settings`
  fixture (`tests/conftest.py`) pointing at `tmp_path` — never the project `data/`.
- `data/`, `model/`, `e2e/` dirs are referenced by CI by name.
- Markers: `e2e`, `integration`. The e2e flow test is the executable spec of the
  offline demo and is slower — exclude it with `-m "not e2e"`.

## Conventions

- Privacy by construction: ingest/store **aggregated zone-hour statistics only**, no
  trip-level identifiers, no real `.env` or secrets committed (D11).
- All predictions are decision-support; the system never issues real actions or
  claims causality. Surface uncertainty, freshness, and limitations.
- CI (`ci.yml`) runs lint + tests on 3.11/3.12 and smoke-tests the Docker image.
