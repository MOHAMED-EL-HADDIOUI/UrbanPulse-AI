# Data Sources and Ingestion

UrbanPulse ingests three primary urban signals at zone-hour resolution.

## Mobility: NYC TLC taxi trips
The official NYC Taxi & Limousine Commission publishes monthly yellow-trip Parquet files. The ingestion adapter downloads configured months and immediately aggregates trip records to zone-hour counts - trip-level identifiers never leave the ingestion module, per the platform's privacy principle. Aggregation columns include trip count, mean/p95 duration, mean distance, mean fare, and passenger counts. Plausibility filters drop trips with distance outside 0-200 km or fare outside 0-1000 USD.

## Air quality: OpenAQ
The OpenAQ v3 API provides station locations and PM2.5/NO2 measurements. The adapter queries stations within 50 km of NYC, fetches hourly measurements in the configured period, and snaps each station's series to its nearest zone. Missing station hours are imputed and visibly flagged (`pm25_flag = imputed`) with a data-age marker so downstream consumers can see data freshness.

## Public service events: 311-style signals
Zone-hour counts of service events (noise, traffic, sanitation, utility, other) feed the cross-domain features and the service-burst anomaly channel.

## Synthetic fallback
When real sources are not configured, a deterministic synthetic generator produces schema-identical tables for 45 days (seed 42), including labeled injected anomalies: mobility spikes, citywide pollution episodes, and service bursts. The extraction manifest records which source produced each table.

## Quality gates
Raw tables must pass blocking quality checks before promotion to silver: schema completeness, non-negative ranges, key uniqueness, timestamp validity, spatial bounds, and missingness limits. Reports are written as machine-readable JSON under `data/reports/quality/`.
