# UrbanPulse AI

**Real-time multimodal urban intelligence and resilience platform.**

UrbanPulse AI ingests mobility, air-quality, and public-service data, produces
zone-level forecasts with calibrated uncertainty, detects anomalies, explains
results through a grounded RAG copilot, and recommends budget-constrained
interventions via a decision engine — all served through a FastAPI backend with a
live dashboard.

The platform runs **fully offline by default** on a deterministic synthetic
generator (seed 42), and switches to real sources (NYC TLC, OpenAQ) when the
corresponding environment variables are configured. Same code paths, same
contracts.

---

## Highlights

- **Medallion lakehouse** (bronze → silver → gold → serving) on local Parquet
  with per-batch manifests and sha256 checksums.
- **Leakage-safe feature engineering** — 38 features per zone-hour (lags ≥1h,
  rolling windows ending 1h before cutoff, calendar encodings, cross-domain
  imputation flags, spatial neighbor aggregates).
- **Quantile forecasting** (XGBoost, 5th/50th/95th percentiles) with
  ridge-quantile fallback when XGBoost is absent, benchmarked against
  persistence / seasonal-naive / linear baselines.
- **Anomaly detection** — Isolation Forest + robust z-scores, severity tiers,
  alert merging, persisted deduplicated alert store, ground-truth recall on the
  15 injected synthetic events.
- **Grounded RAG copilot** — TF-IDF knowledge retrieval over `knowledge/`,
  allowlisted read-only tools, input guardrails (injection/action/scope
  screening) and a grounding gate; pluggable providers (`rule` offline
  extractive, or any OpenAI-compatible endpoint).
- **Decision engine** — intervention catalog with severity-weighted
  effectiveness, budget / quota / count constraints, and human-readable
  rationale.
- **Streaming layer** — historical replayer, broker abstraction (in-memory or
  Kafka), idempotent processor with dead-letter queue.
- **MLOps** — local experiment tracker (MLflow mirror optional), model registry
  with staging transitions, PSI feature-drift monitoring.
- **Dashboard** — static HTML/JS served by the API (no build step).

## Quick start

Python ≥ 3.11. Everything below works with no network access and no `.env`.

```bash
# 1. install (editable) — core deps only
pip install -e .
# optional extras: XGBoost forecaster + dev tools
pip install -e ".[dev,boosting]"

# 2. full offline demo: pipeline -> train -> knowledge index -> serve
make demo            # or on Windows: python scripts/run_pipeline.py && ...

# then open http://127.0.0.1:8000
```

Step by step (each step is independently re-runnable):

```bash
python scripts/check_env.py             # probe deps + resolved data_dir
python scripts/run_pipeline.py          # ingest -> bronze -> silver -> gold
python scripts/run_features.py          # labeled zone-hour feature set
python scripts/train_models.py          # train, evaluate, register, anomaly pass
python scripts/build_knowledge_index.py # copilot TF-IDF index
python scripts/serve.py --port 8000     # API + dashboard
python scripts/smoke_check.py           # end-to-end health probe
```

Real data (optional): copy `.env.example` to `.env` and set
`TLC_PARQUET_BASE_URL` and/or `OPENAQ_BASE_URL` + `OPENAQ_API_KEY`. Leave them
empty to stay offline.

## Tests

```bash
python -m pytest            # 119 tests: unit, data, model, contract, e2e
python -m pytest -m "not e2e"   # skip the full-pipeline flow test
make lint                   # ruff check + format check
```

The e2e flow test runs the entire offline pipeline (ingest → train → stream
replay → copilot → decision) against an isolated temp data dir.

## Configuration

All settings via environment variables (optionally a `.env` file); see
`.env.example` for the full annotated list. Key knobs:

| Variable | Default | Effect |
|---|---|---|
| `URBANPULSE_DATA_DIR` | `./data` | root of lakehouse, artifacts, reports |
| `URBANPULSE_SYNTH_SEED` | `42` | synthetic generator seed (deterministic) |
| `URBANPULSE_SYNTH_DAYS` | `45` | synthetic history length |
| `TLC_PARQUET_BASE_URL` | *(empty)* | real TLC data; empty → synthetic |
| `OPENAQ_BASE_URL` / `OPENAQ_API_KEY` | *(empty)* | real air quality; empty → synthetic |
| `COPILOT_PROVIDER` | `rule` | `rule` (offline) or `openai` (any compatible endpoint) |
| `KAFKA_BOOTSTRAP_SERVERS` | *(empty)* | real broker; empty → in-memory broker |
| `MLFLOW_TRACKING_URI` | *(empty)* | MLflow mirror; empty → local JSONL store |

## API surface

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | liveness + version |
| `/api/status` | GET | pipeline status from the extraction manifest |
| `/api/zones` | GET | zone registry with latest snapshots |
| `/api/zones/{id}/current` | GET | latest zone-hour row |
| `/api/zones/{id}/history` | GET | trailing N hours |
| `/api/zones/{id}/forecast` | GET | quantile forecast (needs trained model) |
| `/api/alerts` | GET | active/recent alerts |
| `/api/stream/replay` | POST | replay N hours of gold data into the broker |
| `/api/stream/stats` | GET | broker topic offsets |
| `/api/models` | GET | registry state |
| `/api/metrics/forecasting` | GET | evaluation metrics per model |
| `/api/drift` | GET | latest PSI drift report |
| `/api/decide` | POST | decision engine over active alerts |
| `/api/copilot/ask` | POST | grounded RAG question answering |
| `/ws/alerts` | WS | live alert feed |

Interactive docs at `/docs` (OpenAPI) once serving. The dashboard is served at
the root URL (`/`) by the same process.

## Documentation

- [docs/architecture.md](docs/architecture.md) — layers, data flow, module map
- [docs/decisions.md](docs/decisions.md) — key design decisions and rationale

## Data handling

The platform works on **aggregated zone-hour statistics only**. No trip-level
identifiers are ingested or stored, personal data is aggregated at the earliest
stage, and the synthetic mode contains no real individual's data. Never commit
a real `.env`; no API keys or secrets belong in the repository.
