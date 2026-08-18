# UrbanPulse AI — Architecture

This document describes the layered architecture, data flow, and module map of
UrbanPulse AI. It is the reference for understanding how a raw observation
becomes a forecast, an alert, an explanation, and a recommended intervention.

## Overview

UrbanPulse AI is organized as a vertical slice of an urban data platform. It is
**offline-by-default**: with no `.env` and no network access it runs entirely on
a deterministic synthetic generator (seed 42). Real-source adapters (NYC TLC,
OpenAQ) plug into the same ingestion boundary when configured, so every
downstream layer is exercised identically in both modes.

```
                 ┌────────────────────────────────────────────────────────┐
   real sources  │                     URBANPULSE                          │
  ┌────────────┐ │                                                        │
  │ NYC TLC    │ │  ┌──────────┐   ┌──────────┐   ┌──────────┐           │
  │ (parquet)  ├─┼─►│ INGESTION├──►│ LAKEHOUSE├──►│ FEATURES │           │
  ├────────────┤ │  │ adapters │   │ bronze   │   │ + labels │           │
  │ OpenAQ v3  ├─┼─►│ + quality│   │ silver   │   │ (leak-   │           │
  └────────────┘ │  │  gates   │   │ gold     │   │  safe)   │           │
  ┌────────────┐ │  └──────────┘   └────┬─────┘   └────┬─────┘           │
  │ synthetic  ├─┼──────────────────────┘              │                 │
  │ (seed 42)  │ │   serving layer ◄───────────────────┘                 │
  └────────────┘ │                                                        │
                 │   ┌────────────┐  ┌────────────┐  ┌────────────┐      │
                 │   │ FORECASTING│  │  ANOMALY   │  │  DRIFT     │      │
                 │   │ quantile + │  │  detector  │  │  monitor   │      │
                 │   │ baselines  │  │  + alerts  │  │  (PSI)     │      │
                 │   └─────┬──────┘  └─────┬──────┘  └────────────┘      │
                 │         │               │                             │
                 │   ┌─────▼───────────────▼─────┐  ┌────────────┐       │
                 │   │      DECISION ENGINE      │  │  COPILOT   │       │
                 │   │  (constrained, catalog)   │  │ (RAG+tools)│       │
                 │   └─────┬─────────────────────┘  └─────┬──────┘       │
                 │         │                              │              │
                 │   ┌─────▼──────────────────────────────▼──────┐       │
                 │   │   FastAPI  +  dashboard  +  /ws/alerts    │       │
                 │   └───────────────────────────────────────────┘       │
                 │                                                        │
                 │   streaming: replayer ─► broker ─► processor          │
                 │   mlops: experiment tracker · registry · drift        │
                 └────────────────────────────────────────────────────────┘
```

## Layers

### 1. Ingestion (`urbanpulse/data/ingestion`, `synthetic.py`, `quality.py`)

Two adapters share one contract: return a normalized, typed `pandas` frame for a
requested time window.

- `tlc.py` — NYC TLC trip records, aggregated to zone-hour `trip_count`.
- `openaq.py` — OpenAQ v3 measurements, aggregated to station-hour `pm25` /
  `no2`.
- `synthetic.py` — deterministic fallback. Builds 45 days of zone-hour data with
  diurnal + weekly seasonality, three correlated domains (mobility, air quality,
  service events), sensor dropout, and **15 labeled injected anomalies** (8
  mobility spikes, 3 citywide pollution episodes, 4 service bursts) used as
  ground truth.

Every batch passes the **quality suite** (`quality.py`): schema, uniqueness,
non-negativity, spatial validity, freshness, and allowed-value checks. Blocking
failures stop the pipeline; warnings are recorded. Results are summarized in the
extraction manifest.

### 2. Lakehouse (`urbanpulse/data/lakehouse.py`, `pipeline.py`)

A four-level medallion on local Parquet:

- **bronze** — raw-as-ingested batches.
- **silver** — cleaned, deduplicated, typed.
- **gold** — the canonical `zone_hour_features_base` fact table, one row per
  zone-hour across all domains.
- **serving** — materialized feature sets for models and the API.

Each write produces a manifest with row counts, column schema, and a
sha256 content checksum, giving lightweight lineage and integrity without a
metastore.

### 3. Zone registry & spatial graph (`urbanpulse/zones`)

A curated set of 56 NYC TLC taxi zones (`TZ-{location_id:03d}`) with centroid
coordinates, profiles, and hub scores. A neighbor graph connects zones within
1300 m (with a 3-nearest fallback guaranteeing ≥1 neighbor) and powers spatial
features and citywide-alert propagation.

### 4. Features (`urbanpulse/features`)

- `temporal.py` — lags (≥1h to avoid leakage), rolling windows that end **1h
  before** the cutoff, and calendar encodings (hour, day-of-week, weekend,
  cyclic sin/cos).
- `spatial.py` — previous-hour neighbor aggregates (trip + pm25 means).
- `cross` (`builder.py`) — cross-domain alignment, imputation of gaps, and
  explicit `*_imputed` flags so models can distinguish measured from filled
  values.
- Labels — forward shifts `y_h1`, `y_h3`, `y_h6` for the three forecast
  horizons.

The builder emits a fixed 38-column `FEATURE_COLUMNS` set and a chronological
`train/val/test` split (~30/5/5 days) that never lets a test timestamp precede a
training timestamp.

### 5. Forecasting (`urbanpulse/ml`)

- `quantile.py` — `QuantileEnsembleModel`: three XGBoost regressors predicting
  the 5th / 50th / 95th percentiles, so every forecast carries a calibrated
  interval. Falls back to ridge + empirical residual quantiles when XGBoost is
  absent (same interface).
- `baselines.py` — persistence, seasonal-naive, and linear baselines for skill
  comparison.
- `metrics.py` — MAE, RMSE, sMAPE, interval coverage, pinball loss, and skill.
- `training.py` / `orchestrate.py` — trains all horizons, evaluates against
  baselines, registers artifacts, and runs the anomaly + drift passes.

### 6. Anomaly detection & alerting (`urbanpulse/anomaly`)

- `detector.py` — Isolation Forest (on lag/rolling/calendar/trip features) plus
  robust z-scores; combined score in [0,1] with a human-readable reason.
- `alerts.py` — severity tiers (critical/high/medium/low by score), merging of
  contiguous anomalous hours into single alerts, deduplicated persistent store,
  and a ground-truth evaluator that computes recall/precision against the
  injected events.

### 7. Streaming (`urbanpulse/stream`)

- `broker.py` — a `Broker` abstraction with an in-memory implementation and a
  Kafka implementation; the factory falls back gracefully when `kafka-python` is
  missing.
- `replayer.py` — replays a window of gold data onto the `zone_hour` topic.
- `processor.py` — idempotent consumer: enriches incoming rows with history,
  scores them, emits alerts, and routes failures to a dead-letter topic.

### 8. Decision engine (`urbanpulse/decision`)

A transparent, constraint-satisfaction recommender. Given active alerts it
infers an anomaly kind, filters a small intervention catalog by kind and
`min_effectiveness`, applies severity-weighted effectiveness, and enforces
budget / per-zone quota / max-intervention constraints. Every plan carries a
human-readable rationale. It never "optimizes away" accountability — outputs are
recommendations, not actions.

### 9. Copilot (RAG) (`urbanpulse/llm`)

- `knowledge.py` — TF-IDF index over the markdown corpus in `knowledge/`,
  cached to disk and invalidated by content hash.
- `guardrails.py` — input screening (prompt injection, action keywords,
  out-of-scope), a length cap, and a grounding gate that refuses answers whose
  retrieval similarity is below threshold.
- `tools.py` — an allowlist of read-only tools (zone status, alerts, forecasts,
  metrics, etc.).
- `providers.py` — pluggable answer generation: an offline **rule-based
  extractive** provider (default) or any OpenAI-compatible chat endpoint.
- `copilot.py` — orchestrates screen → retrieve → tool-call → ground → answer,
  always returning citations.

### 10. API & dashboard (`urbanpulse/api`, `static/`)

FastAPI app exposing the endpoint surface in the README plus a `/ws/alerts`
WebSocket feed and a static dashboard served at `/`. Dependencies are injected
through module-level getters (`deps.py`), which keeps the routes monkeypatchable
for tests.

### 11. MLOps (`urbanpulse/tracking`)

- `experiments.py` — local JSONL experiment store (optional MLflow mirror).
- `registry.py` — model registry with Staging → Production → Archived
  transitions and single-active-Production enforcement.
- `drift.py` — PSI-based feature-drift monitoring with reports.

## Data flow (offline demo)

1. `run_pipeline.py` → synthetic ingest → quality gates → bronze/silver/gold.
2. `run_features.py` → gold → labeled feature set → serving table.
3. `train_models.py` → split → train quantile + baselines → evaluate →
   register → anomaly pass → drift report.
4. `build_knowledge_index.py` → TF-IDF index from `knowledge/`.
5. `serve.py` → API + dashboard; `/api/stream/replay` drives the streaming
   path; `/api/decide` and `/api/copilot/ask` serve decisions and explanations.

## Module map

| Package | Responsibility |
|---|---|
| `urbanpulse.settings` | frozen `Settings` dataclass, path layout, env loading |
| `urbanpulse.zones` | zone registry, haversine, neighbor graph |
| `urbanpulse.data` | ingestion adapters, synthetic gen, quality, lakehouse, pipeline |
| `urbanpulse.features` | temporal/spatial/cross features, labels, split |
| `urbanpulse.ml` | quantile model, baselines, metrics, training, orchestration |
| `urbanpulse.anomaly` | detector, alert engine, ground-truth eval |
| `urbanpulse.stream` | broker, replayer, processor |
| `urbanpulse.decision` | constrained intervention engine |
| `urbanpulse.llm` | knowledge index, guardrails, tools, providers, copilot |
| `urbanpulse.tracking` | experiments, registry, drift |
| `urbanpulse.api` | FastAPI app, dependencies, WebSocket feed |

## External integrations (optional)

Heavy production dependencies are adapters, not requirements: Spark (scale-out
lakehouse), Kafka (durable broker), MLflow (managed tracking), and an LLM
endpoint (generated answers). Each has a local fallback, so the core never
hard-depends on them. See `docs/decisions.md`.
