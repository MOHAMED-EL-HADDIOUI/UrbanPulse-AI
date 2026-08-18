# UrbanPulse Platform Overview

UrbanPulse AI is a real-time multimodal urban intelligence and resilience platform for New York City. It ingests mobility (taxi), air-quality, and public-service data, fuses them into zone-hour analytics, forecasts demand, detects anomalies, and recommends constrained interventions.

## Architecture
The platform follows a medallion lakehouse: bronze stores immutable raw copies, silver cleans and normalizes, gold produces the analytical zone-hour table, and serving holds labeled feature sets. Spatial resolution is the NYC TLC taxi zone (stable ids `TZ-<location_id>`); the temporal unit is the 1-hour window.

## Components
- **Data platform**: ingestion adapters (NYC TLC Parquet, OpenAQ v3) with a deterministic synthetic fallback, quality gates, and manifests with checksums.
- **ML foundation**: forecasting baselines (persistence, seasonal naive, rolling mean, linear trend) plus a quantile ensemble (XGBoost 5/50/95 percentiles) evaluated on a strict chronological split.
- **Anomaly detection**: robust statistical z-scores layered with an Isolation Forest; alerts are thresholded, merged, and persisted.
- **Streaming**: a broker abstraction (in-memory by default, Kafka-compatible), a historical replayer, and an idempotent processor with dead-lettering.
- **Decision engine**: constraint-bounded intervention recommendation (budget, quotas, minimum effectiveness) over a transparent intervention catalog.
- **Copilot**: a grounded RAG assistant with TF-IDF retrieval, read-only allowlisted tools, and abstention when evidence is weak.

## Operating model
Everything is offline-first: with no external configuration the platform runs end-to-end on synthetic-but-realistic data with deterministic seeding. Real sources plug in by setting environment variables only; no code changes are required.
