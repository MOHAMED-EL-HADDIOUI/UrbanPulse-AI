# UrbanPulse AI

## Real-Time Multimodal Urban Intelligence and Resilience Platform

> **Project type:** AI engineering, big-data engineering, MLOps, geospatial analytics, multimodal AI, and decision intelligence  
> **Portfolio objective:** Demonstrate the ability to design, build, evaluate, deploy, and explain a production-style AI platform from raw data ingestion to user-facing decision support.  
> **Recommended implementation scope:** One city, one primary prediction problem, one streaming workflow, and one AI copilot for the first complete release.

---

## 1. Executive summary

UrbanPulse AI is a portfolio-grade platform that helps urban analysts and operations teams understand and anticipate city conditions. It combines mobility data, environmental measurements, public-service events, weather variables, geographic information, and satellite imagery into one lakehouse and intelligence layer.

The platform does not merely display historical charts. It performs four connected tasks:

1. It **ingests and harmonizes large-scale batch and streaming data**.
2. It **predicts future mobility and environmental risk by geographic zone**.
3. It **detects unusual events and explains their likely causes**.
4. It **recommends possible interventions through a constrained decision engine and a grounded LLM copilot**.

A typical user question could be:

> “Which zones are likely to experience abnormal mobility demand and poor air quality during the next three hours, what evidence supports this forecast, and which intervention offers the best trade-off between impact, cost, and fairness?”

The system answers with a map, time-series forecast, confidence interval, evidence records, model version, data timestamp, and recommended actions. This creates a coherent demonstration of data engineering, machine learning, generative AI, MLOps, and product engineering.

UrbanPulse should be presented as a **decision-support system**, not as an autonomous authority. Its forecasts and recommendations are intended to support human analysis. The product must clearly expose uncertainty, data freshness, limitations, and the difference between correlation and causation.

---

## 2. Why this is an excellent AI-engineering portfolio project

A typical beginner project trains one model on one static dataset. UrbanPulse demonstrates the complete engineering lifecycle:

| Portfolio dimension | Evidence shown by UrbanPulse |
|---|---|
| Data engineering | API ingestion, Parquet files, schema validation, partitioning, incremental processing, data-quality monitoring |
| Big-data engineering | Kafka or Redpanda, Spark Structured Streaming, lakehouse storage, distributed aggregations |
| Machine learning | Forecasting, anomaly detection, geospatial features, computer vision, uncertainty estimation |
| Deep learning | Temporal models, graph-based modeling, transformer-based or segmentation-based vision models |
| Generative AI | Retrieval-augmented generation, structured outputs, tool calling, source grounding, guardrails |
| Software engineering | Modular Python packages, typed APIs, tests, dependency management, code quality checks |
| MLOps | Experiment tracking, model registry, drift monitoring, reproducible pipelines, model cards |
| Cloud and DevOps | Docker, object storage, infrastructure-as-code, CI/CD, observability, deployment documentation |
| Product thinking | Personas, user journeys, dashboard design, alert workflow, decision-support narrative |
| Responsible AI | Uncertainty, data lineage, model limitations, neighborhood-level error analysis, privacy considerations |

The project is intentionally designed so that the technologies have a clear purpose. You should not add a tool merely to make the stack longer. A professional portfolio is judged by architectural coherence, reproducibility, evaluation quality, and the ability to explain trade-offs.

---

## 3. Product vision

### 3.1 Vision statement

> UrbanPulse AI transforms heterogeneous urban data into transparent, real-time forecasts and evidence-based recommendations that help people understand what is happening, what may happen next, and which actions are worth considering.

### 3.2 Mission

The mission is to build a technically credible and socially responsible urban-intelligence platform that demonstrates how modern AI and big-data systems can support mobility planning, environmental monitoring, and public-service operations.

### 3.3 Target users

| User | Main question | Product value |
|---|---|---|
| Urban operations analyst | “Where is abnormal activity happening now?” | A live map, alerts, filters, and evidence |
| Mobility planner | “What will demand look like later today?” | Forecasts by zone and time horizon |
| Environmental analyst | “Where are pollution risks increasing?” | Air-quality layers, anomaly detection, and spatial comparisons |
| Data scientist | “Why did the model produce this result?” | Features, confidence intervals, explanations, model versions |
| Engineering manager | “Is the platform reliable?” | Freshness, latency, drift, pipeline, and service metrics |
| Executive or interviewer | “Can this system create operational value?” | A concise scenario-based demo with measurable results |

### 3.4 Core user journey

1. The user opens the dashboard and sees the current status of the selected city.
2. The user filters the map by time, zone, metric, severity, or data source.
3. The platform highlights an active anomaly and shows the underlying evidence.
4. The forecasting layer estimates the next three to twenty-four hours.
5. The user asks the copilot to explain the situation.
6. The copilot retrieves trusted facts and calls the relevant prediction tools.
7. The user runs an intervention simulation.
8. The platform compares projected impact, operational cost, response time, and geographic fairness.
9. The user exports a report containing the forecast, assumptions, evidence, and model version.

---

## 4. Problem statement

Cities generate large amounts of mobility, environmental, administrative, and geospatial data. These sources usually differ in schema, frequency, spatial resolution, reliability, and access method. A useful platform must therefore solve two problems simultaneously:

1. It must create a reliable analytical foundation from heterogeneous data.
2. It must convert analysis into understandable, evidence-backed decisions.

UrbanPulse addresses this challenge by treating the city as a dynamic spatiotemporal system. Geographic zones are represented as locations with time-dependent conditions. Nearby zones influence one another, events arrive continuously, and forecasts may degrade when behavior or data quality changes.

The initial release focuses on a manageable, measurable problem:

> **Predict abnormal mobility demand and environmental risk by geographic zone, detect emerging events in a simulated real-time stream, and explain the results through a grounded AI copilot.**

The system can later be extended with satellite imagery, optimization, and additional cities.

---

## 5. Project goals and non-goals

### 5.1 Goals

The project must:

- ingest at least two official or openly accessible real-world data sources;
- store raw and curated data in a reproducible lakehouse-style structure;
- implement batch and streaming data paths;
- produce zone-level forecasts with a strong baseline and at least one advanced model;
- detect anomalies and show evidence for each alert;
- expose predictions through a typed API;
- provide a geospatial dashboard with real-time updates;
- implement an evidence-grounded LLM copilot with tool calling;
- track model versions, feature versions, data timestamps, and evaluation results;
- include tests, monitoring, documentation, and a reproducible local deployment;
- present transparent limitations instead of claiming unsupported accuracy or causality.

### 5.2 Non-goals for the first release

The first release should not attempt to create a complete city-management platform. It should not claim to control traffic signals, dispatch emergency services, identify individuals, make legally binding decisions, or replace professional urban analysts. It should not depend on private personal data or unverified claims about individual behavior.

A focused project with a complete working demonstration is more valuable than a large project with many unfinished modules.

---

## 6. Recommended scope levels

### 6.1 Minimum viable project

The MVP should contain one city, one mobility dataset, one air-quality source, one geographic indexing strategy, one forecasting model, one anomaly detector, one FastAPI service, and one dashboard.

| MVP component | Required result |
|---|---|
| Data ingestion | Download or query historical mobility and air-quality data |
| Storage | Raw, cleaned, and feature-level Parquet datasets |
| Spatial model | Zone identifiers, coordinates, and geographic joins |
| Forecasting | Predict demand or pollution for the next few time steps |
| Anomaly detection | Generate severity-ranked alerts |
| API | Serve zones, forecasts, alerts, and metrics |
| Dashboard | Map, timeline, filters, forecast view, alert details |
| Documentation | Architecture, setup, evaluation, model card, limitations |

### 6.2 Professional release

The professional release adds Spark, Kafka or Redpanda, MLflow, drift monitoring, PostgreSQL/PostGIS, a RAG copilot, structured tool calls, and CI/CD.

### 6.3 Advanced release

The advanced release adds satellite imagery, a temporal graph neural network, an intervention optimizer, uncertainty calibration, feature-store concepts, Kubernetes deployment, and a full observability stack.

| Release | Main purpose | Suggested timeline |
|---|---|---:|
| MVP | Demonstrate a complete vertical slice | 4–6 weeks |
| Professional | Demonstrate production-style AI engineering | 8–12 weeks |
| Advanced | Demonstrate research depth and platform breadth | 12–20 weeks |

---

## 7. Data sources

Use real data whenever possible. The NYC Open Data portal publishes free public datasets from city agencies and partners [1]. The NYC Taxi and Limousine Commission provides trip records with pickup and drop-off timestamps, locations, distances, fares, passenger counts, and related fields; the published files are available in Parquet format [2]. OpenAQ provides an open air-quality API and aggregates measurements from many sources [3]. Copernicus Data Space provides APIs and Python-accessible interfaces for Earth-observation data and collections [4].

### 7.1 Primary data sources

| Source | Role | Expected fields or objects | Recommended first use |
|---|---|---|---|
| [NYC TLC Trip Record Data][2] | Mobility activity | Pickup time, drop-off time, pickup zone, drop-off zone, trip distance, fare, passenger count | Aggregate trips by zone and time window |
| [OpenAQ][3] | Environmental monitoring | Measurement time, latitude, longitude, pollutant, value, unit, source | Create pollution time series and spatial features |
| [NYC Open Data][1] | Public incidents and services | Event type, creation time, location, status, text fields | Optional event forecasting and text classification |
| [Copernicus Data Space APIs][4] | Satellite and Earth observation | Raster imagery, product metadata, time, geographic footprint | Advanced land-cover or urban-change module |
| OpenStreetMap or equivalent open geographic data | Network and context | Roads, points of interest, buildings, land use | Create graph edges and spatial context |

### 7.2 Data-source selection strategy

Start with one month or one quarter of data for development. Process a larger historical period only after the pipeline is correct. Large data should be used to demonstrate scalability, but it should not become a substitute for engineering discipline.

For each source, record:

| Metadata field | Example content |
|---|---|
| Source name | NYC TLC Yellow Taxi Trip Records |
| Source URL | Official data page or API endpoint |
| Access date | Date of extraction |
| Coverage period | Start and end timestamp |
| Spatial resolution | Taxi zone, sensor coordinate, raster pixel, or administrative area |
| Refresh frequency | One-time, daily, monthly, or near-real-time |
| License and terms | Link to the source terms |
| Known limitations | Missingness, reporting delay, measurement bias, schema changes |
| Hash or version | File checksum, dataset version, or extraction manifest |

### 7.3 Data ethics and governance

The project should use aggregated and public information. Do not attempt to identify people, infer sensitive personal attributes, or expose individual movement histories. If trip-level data is used for modeling, transform it into aggregated zone-time features as early as possible and remove unnecessary identifiers from analytical tables.

The dashboard should display a data disclaimer. For example:

> “UrbanPulse presents aggregated analytical estimates based on public data. Forecasts may be affected by missing measurements, reporting delays, spatial bias, and changes in the underlying data-generating process. Outputs are for research and decision-support demonstration only.”

---

## 8. System architecture

### 8.1 Logical architecture

```mermaid
flowchart LR
    A[Official APIs and Parquet files] --> B[Ingestion services]
    B --> C[Raw object storage]
    B --> D[Streaming broker]
    C --> E[Batch transformations]
    D --> F[Streaming transformations]
    E --> G[Curated lakehouse tables]
    F --> G
    G --> H[Feature generation]
    H --> I[Feature tables]
    I --> J[Model training]
    J --> K[Model registry]
    K --> L[Inference service]
    G --> M[Search and vector index]
    M --> N[RAG copilot]
    L --> O[FastAPI gateway]
    N --> O
    O --> P[Web dashboard]
    L --> Q[Monitoring]
    J --> Q
    E --> Q
```

### 8.2 Physical architecture for local development

| Component | Local implementation | Production-compatible alternative |
|---|---|---|
| Object storage | MinIO | Amazon S3, Google Cloud Storage, Azure Blob Storage |
| Event broker | Redpanda or Kafka | Managed Kafka, Confluent, Amazon MSK |
| Processing | Spark, Polars, DuckDB | Spark cluster or managed processing service |
| Relational database | PostgreSQL with PostGIS | Managed PostgreSQL/PostGIS |
| Search | OpenSearch | Managed OpenSearch or Elasticsearch |
| Vector retrieval | pgvector or Qdrant | Managed vector database |
| Model tracking | MLflow | Managed MLflow or cloud model registry |
| Metrics | Prometheus and Grafana | Managed monitoring service |
| API | FastAPI and Uvicorn | Containerized service behind a gateway |
| Frontend | React with MapLibre or deck.gl | Static hosting or containerized web application |
| Deployment | Docker Compose | Kubernetes, ECS, Nomad, or another orchestrator |

### 8.3 Architectural principles

The architecture should follow these principles:

1. **Separate raw, cleaned, and feature data.** Never overwrite the raw source.
2. **Make every transformation reproducible.** Store code version, input version, execution time, and output location.
3. **Treat time and geography as first-class dimensions.** Every prediction must have a timestamp, horizon, zone, model version, and confidence information.
4. **Separate model inference from explanation.** A language model may explain a prediction, but it must not silently change the numerical result.
5. **Keep external actions out of the first version.** The system may simulate interventions but must not send commands to real city infrastructure.
6. **Design for degraded operation.** If one data source fails, the dashboard should show a stale-data warning rather than fabricate a result.

---

## 9. Data platform design

### 9.1 Lakehouse zones

Use a medallion-style structure, but treat it as an implementation convention rather than a claim that every table must be physically separate.

| Zone | Purpose | Example contents |
|---|---|---|
| Bronze | Immutable source representation | Original JSON, CSV, Parquet, metadata, extraction manifests |
| Silver | Cleaned and normalized data | Valid timestamps, standardized units, deduplicated events |
| Gold | Analytical and model-ready tables | Zone-time aggregates, features, labels, forecasts, alerts |
| Serving | Low-latency API tables | Current alerts, latest forecasts, map tiles, dashboard summaries |

Recommended object-storage layout:

```text
s3://urbanpulse/
├── bronze/
│   ├── tlc/year=2025/month=01/
│   ├── openaq/date=2025-01-01/
│   └── copernicus/collection=sentinel-2/date=2025-01-01/
├── silver/
│   ├── mobility_trips/
│   ├── air_quality_measurements/
│   └── public_events/
├── gold/
│   ├── zone_time_features/
│   ├── forecasting_labels/
│   ├── anomaly_features/
│   └── satellite_features/
└── manifests/
    ├── extraction_manifest.json
    └── schema_versions/
```

### 9.2 Canonical time representation

Store all event times in UTC and retain the original local timezone when necessary. Use a consistent time-window convention such as fifteen-minute, thirty-minute, or one-hour buckets. The initial MVP should use one-hour windows for simplicity, then evaluate whether smaller windows add value.

Each prediction record should include:

```text
prediction_id
zone_id
created_at_utc
forecast_for_utc
horizon_minutes
metric_name
prediction_value
lower_bound
upper_bound
model_name
model_version
feature_version
data_cutoff_utc
```

### 9.3 Canonical geography representation

Use a stable `zone_id` as the main key. Store geometry in PostGIS and use H3 or another spatial index for point-to-cell aggregation if needed.

```text
zone_id
zone_name
city_id
geometry
centroid_lat
centroid_lon
area_square_meters
population_band_optional
metadata_version
```

Avoid using sensitive demographic data in the core prediction path unless there is a clear, ethical, and documented reason. If demographic information is used for fairness analysis, separate it from operational features and restrict access.

### 9.4 Mobility table

```sql
CREATE TABLE mobility_trip_silver (
    trip_id_hash TEXT,
    source_name TEXT NOT NULL,
    pickup_time_utc TIMESTAMPTZ NOT NULL,
    dropoff_time_utc TIMESTAMPTZ,
    pickup_zone_id TEXT NOT NULL,
    dropoff_zone_id TEXT,
    trip_distance_km DOUBLE PRECISION,
    duration_minutes DOUBLE PRECISION,
    passenger_count INTEGER,
    fare_amount DOUBLE PRECISION,
    ingestion_timestamp_utc TIMESTAMPTZ NOT NULL,
    source_file_version TEXT NOT NULL,
    quality_status TEXT NOT NULL
);
```

Do not retain more trip-level detail than the project requires. For most model features, aggregate quickly:

```sql
CREATE TABLE mobility_zone_hour_gold (
    zone_id TEXT NOT NULL,
    window_start_utc TIMESTAMPTZ NOT NULL,
    trip_count INTEGER NOT NULL,
    mean_duration_minutes DOUBLE PRECISION,
    p95_duration_minutes DOUBLE PRECISION,
    mean_distance_km DOUBLE PRECISION,
    mean_fare_amount DOUBLE PRECISION,
    missing_rate DOUBLE PRECISION,
    source_version TEXT NOT NULL,
    PRIMARY KEY (zone_id, window_start_utc)
);
```

### 9.5 Air-quality table

```sql
CREATE TABLE air_quality_measurement_silver (
    measurement_id TEXT NOT NULL,
    source_name TEXT NOT NULL,
    station_id TEXT,
    measured_at_utc TIMESTAMPTZ NOT NULL,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    pollutant TEXT NOT NULL,
    value DOUBLE PRECISION,
    unit TEXT,
    quality_flag TEXT,
    ingestion_timestamp_utc TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (measurement_id)
);
```

Aggregate measurements to a zone-time table using the nearest station, spatial interpolation, or a documented fallback strategy. The fallback must be visible in the metadata so that the model can distinguish direct measurements from imputed values.

### 9.6 Alert table

```sql
CREATE TABLE urban_alert (
    alert_id UUID PRIMARY KEY,
    zone_id TEXT NOT NULL,
    detected_at_utc TIMESTAMPTZ NOT NULL,
    event_start_utc TIMESTAMPTZ,
    metric_name TEXT NOT NULL,
    severity TEXT NOT NULL,
    anomaly_score DOUBLE PRECISION NOT NULL,
    baseline_value DOUBLE PRECISION,
    observed_value DOUBLE PRECISION,
    explanation JSONB,
    source_evidence JSONB,
    status TEXT NOT NULL,
    detector_version TEXT NOT NULL
);
```

### 9.7 Data-quality checks

Every ingestion job should validate at least:

| Check | Example rule | Action on failure |
|---|---|---|
| Schema | Required columns exist | Fail the batch and create an alert |
| Type | Timestamp parses correctly | Quarantine invalid rows |
| Range | Distance and duration are non-negative | Flag or remove impossible values |
| Completeness | Required zone and timestamp fields are present | Report missingness by source |
| Uniqueness | Event or measurement identifier is not duplicated | Deduplicate using a documented rule |
| Freshness | Latest event falls within expected delay | Mark the source as stale |
| Spatial validity | Coordinates fall within valid geographic bounds | Quarantine invalid records |
| Unit consistency | Pollutant units are standardized | Convert or reject unknown units |

Use Great Expectations, Pandera, or custom validation functions. Store quality results as machine-readable artifacts, not only as console logs.

---

## 10. Feature engineering

### 10.1 Temporal features

Create features from the time index rather than using raw timestamps directly:

- hour of day encoded with sine and cosine;
- day of week;
- weekend indicator;
- holiday indicator if a trustworthy calendar source is available;
- lagged target values;
- rolling mean and rolling standard deviation;
- time since the last anomaly;
- time since the last valid measurement;
- data age in minutes.

### 10.2 Spatial features

Useful spatial features include:

- zone-level historical averages;
- neighboring-zone demand;
- incoming and outgoing flows;
- distance to high-activity areas;
- density of roads or points of interest;
- spatial lag of pollution values;
- number of nearby active alerts;
- H3 or zone embedding;
- graph degree and centrality for the mobility network.

### 10.3 Cross-domain features

Cross-domain features connect mobility to environmental conditions:

- mobility demand during the previous hour;
- recent changes in trip duration;
- recent pollutant measurements;
- missingness indicators;
- weather variables if added later;
- public-service event counts near the zone;
- satellite-derived land-cover or vegetation features.

### 10.4 Leakage prevention

Every feature must be available at the prediction timestamp. Do not use future observations, post-event labels, or information created after the forecast cutoff. Maintain a feature cutoff test that verifies the maximum timestamp used by a feature is less than or equal to the prediction cutoff.

---

## 11. Machine-learning system

### 11.1 Forecasting objective

The primary forecasting task is to predict a target such as:

```text
trip_count(zone_id, t + horizon)
```

or:

```text
pollutant_value(zone_id, t + horizon)
```

The initial target should be one metric, one spatial granularity, and one horizon. Example configuration:

```yaml
target: trip_count
spatial_unit: zone_id
aggregation_window: 1h
forecast_horizons: [1h, 3h, 6h]
training_window: 90d
```

### 11.2 Baselines

Implement simple baselines before advanced models:

| Baseline | Description |
|---|---|
| Persistence | The next value equals the latest observed value |
| Seasonal naive | The next value equals the same hour on a previous day or week |
| Rolling mean | Forecast equals the recent moving average |
| Linear model | Regularized regression using temporal features |
| XGBoost | Gradient-boosted tree model using engineered features |

The baseline report should show whether the advanced model actually improves performance.

### 11.3 Advanced forecasting models

Choose one advanced model for the first professional release.

#### Option A: Temporal Fusion Transformer

This option is suitable for demonstrating deep temporal modeling, multiple input types, variable importance, and multi-horizon forecasting. It requires careful training and more compute than the baseline.

#### Option B: Temporal Graph Neural Network

Represent zones as graph nodes and connect zones based on geographic adjacency or mobility flow. The model learns temporal behavior and spatial relationships. This option is especially attractive because it connects geospatial engineering with graph deep learning.

#### Option C: Spatiotemporal convolution or attention model

Represent the city as a spatial grid or zone sequence and learn interactions across space and time. This can be easier to visualize but may be less natural than a graph when zones have irregular boundaries.

### 11.4 Prediction intervals

The system should return a central estimate and an uncertainty interval. Possible methods include quantile regression, conformal prediction, ensemble variance, or probabilistic forecasting. The portfolio documentation must explain the selected method and report interval coverage on a held-out time period.

### 11.5 Forecasting pseudocode

```python
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ForecastRequest:
    zone_id: str
    forecast_for_utc: datetime
    horizon_minutes: int


def build_features(zone_id: str, cutoff_utc: datetime) -> dict[str, float]:
    """Build features using data available no later than cutoff_utc."""
    # Load only records with event_time <= cutoff_utc.
    # Add lag, rolling, temporal, spatial, and freshness features.
    return {
        "lag_1": 0.0,
        "lag_24": 0.0,
        "rolling_mean_6": 0.0,
        "neighbor_activity": 0.0,
        "data_age_minutes": 0.0,
    }


def predict(request: ForecastRequest) -> dict:
    features = build_features(request.zone_id, request.forecast_for_utc)
    value, lower, upper = model.predict_with_interval(features)
    return {
        "zone_id": request.zone_id,
        "forecast_for_utc": request.forecast_for_utc.isoformat(),
        "prediction": float(value),
        "lower_bound": float(lower),
        "upper_bound": float(upper),
        "model_version": model.version,
    }
```

The code above is a design example. The real implementation must include model loading, validation, error handling, feature-version checks, and observability.

---

## 12. Anomaly-detection system

### 12.1 Anomaly types

| Anomaly type | Example |
|---|---|
| Volume spike | Trip count is unusually high for the same zone and hour |
| Duration spike | Travel duration increases sharply while demand remains stable |
| Pollution spike | A pollutant measurement is unusually high relative to local history |
| Spatial anomaly | One zone differs substantially from neighboring zones |
| Data anomaly | A sensor or source stops updating or changes units |
| Multivariate anomaly | Several metrics change together in an unusual pattern |

### 12.2 Detection strategy

Use a layered detector:

1. A statistical rule creates a transparent first alert.
2. Isolation Forest detects unusual feature combinations.
3. A change-point detector identifies sustained level shifts.
4. An optional autoencoder detects high-dimensional reconstruction error.
5. A human-readable explanation summarizes which features contributed to the alert.

Do not treat every unusual value as a real-world incident. An alert can indicate either a real urban event or a data-quality issue. The alert schema should include an `alert_kind` such as `operational`, `environmental`, `data_quality`, or `unknown`.

### 12.3 Alert scoring

Define a reproducible severity score. One example is:

```text
severity_score =
    0.40 * normalized_anomaly_score
  + 0.20 * persistence_score
  + 0.15 * spatial_extent_score
  + 0.15 * data_confidence_score
  + 0.10 * operational_priority_score
```

The coefficients are design parameters, not scientific truths. Document them, version them, and test their sensitivity.

### 12.4 Alert lifecycle

```text
detected -> acknowledged -> investigating -> resolved
                         \-> dismissed_as_data_issue
```

The dashboard should allow a user to acknowledge or dismiss an alert in the local demo. If authentication is implemented, store the user ID and timestamp. Never silently delete alerts.

---

## 13. Satellite and computer-vision module

This module is optional for the MVP and recommended for the advanced release.

### 13.1 Objective

Use satellite imagery to derive spatial context or detect changes that can enrich urban forecasts. Candidate outputs include land-cover classification, vegetation features, surface-change indicators, construction-related change, or heat-related spatial patterns.

### 13.2 Processing pipeline

```text
Copernicus catalog query
        |
        v
Download or process imagery through an official API
        |
        v
Cloud and quality filtering
        |
        v
Geospatial reprojection and clipping
        |
        v
Raster normalization and tiling
        |
        v
Vision inference or feature extraction
        |
        v
Zone-level aggregation
        |
        v
Join with mobility and environmental features
```

### 13.3 Model options

| Task | Model option | Output |
|---|---|---|
| Land-cover classification | CNN or Vision Transformer | Class probabilities per tile |
| Semantic segmentation | U-Net or SegFormer | Pixel-level class mask |
| Change detection | Siamese network or image differencing | Change score or mask |
| Embedding extraction | Pretrained vision encoder | Vector representation per tile |

### 13.4 Evaluation

Use a time-based or geography-based holdout. Report IoU for segmentation, F1 for classification or change detection, and inference time. Include representative visual examples with predicted masks and explain common errors such as cloud contamination, shadows, seasonal changes, and resolution limitations.

### 13.5 Responsible interpretation

Satellite-derived indicators are not direct proof of human activity, legal violations, or individual behavior. They should be treated as spatial signals that require validation and contextual interpretation.

---

## 14. Decision and intervention engine

### 14.1 Purpose

Prediction tells the user what may happen. The decision engine explores what could be done under explicit assumptions. It must not claim to know the true causal effect of an intervention unless a valid causal design has been implemented.

### 14.2 Candidate interventions

Use abstract, simulated interventions rather than real control commands:

- redistribute simulated mobility capacity across zones;
- prioritize inspection or maintenance resources;
- suggest public-transport capacity adjustments;
- recommend additional data collection near an uncertain zone;
- test a temporary routing or demand-management scenario;
- allocate a fixed number of response units in a simulation.

### 14.3 Optimization formulation

For a set of zones `Z` and candidate actions `A`, define a multi-objective score:

```text
minimize:
    w1 * predicted_congestion
  + w2 * predicted_pollution_risk
  + w3 * operational_cost
  + w4 * response_time
  + w5 * inequality_penalty
  + w6 * uncertainty_penalty
```

Subject to:

```text
budget <= available_budget
resources <= available_resources
actions_per_zone <= zone_limit
response_time <= maximum_response_time
```

The weights should be user-configurable in the demo. Display the assumptions and show how the recommendation changes when the weights change.

### 14.4 Optimization outputs

Each recommendation should contain:

```json
{
  "scenario_id": "scenario-2026-001",
  "actions": [
    {
      "zone_id": "zone-12",
      "action": "allocate_capacity",
      "amount": 4
    }
  ],
  "objective_score": 0.62,
  "estimated_cost": 1200.0,
  "estimated_risk_reduction": 0.18,
  "uncertainty": "medium",
  "assumptions": [
    "Historical relationships are used as a simulation proxy.",
    "The intervention effect is not causally validated."
  ]
}
```

---

## 15. Generative-AI copilot

### 15.1 Copilot role

The copilot is an analytical assistant. It should answer questions using current platform data, model outputs, data dictionaries, and project documentation. It should not invent forecasts, modify raw data, or make claims that are absent from retrieved evidence.

### 15.2 RAG knowledge sources

Index documents such as:

- source data dictionaries;
- dataset metadata and refresh information;
- model cards;
- feature definitions;
- evaluation reports;
- alert explanations;
- architecture decisions;
- limitations and responsible-use documentation;
- user-facing operating procedures.

Store document metadata:

```text
document_id
source_url
source_type
version
created_at
updated_at
chunk_id
access_scope
```

### 15.3 Tools exposed to the copilot

| Tool | Purpose | Read-only? |
|---|---|---|
| `get_current_status` | Return latest metrics and freshness | Yes |
| `get_forecast` | Return forecasts for a zone and horizon | Yes |
| `get_active_alerts` | Return alerts matching filters | Yes |
| `compare_zones` | Compare selected metrics | Yes |
| `explain_prediction` | Return feature contribution and model metadata | Yes |
| `retrieve_evidence` | Search documentation and source records | Yes |
| `run_intervention_simulation` | Run a sandboxed scenario | Yes, simulated |
| `export_analysis` | Create a report from selected results | Controlled |

The copilot should receive typed tool schemas and should return structured JSON internally before rendering a natural-language response.

### 15.4 Copilot response contract

```json
{
  "answer": "The highest near-term risk is concentrated in ...",
  "confidence": "medium",
  "data_cutoff_utc": "2026-08-18T12:00:00Z",
  "model_versions": ["forecast-v3", "anomaly-v2"],
  "evidence": [
    {
      "type": "forecast",
      "zone_id": "zone-12",
      "metric": "trip_count",
      "value": 1250,
      "source": "forecast_service"
    }
  ],
  "limitations": [
    "The air-quality source is delayed by 35 minutes.",
    "The intervention result is a simulation rather than a causal estimate."
  ],
  "recommended_next_step": "Inspect the active alert and compare neighboring zones."
}
```

### 15.5 Guardrails

The copilot must:

- state when data is stale or missing;
- distinguish observed values, forecasts, simulations, and interpretations;
- refuse to identify individuals or infer sensitive personal traits;
- refuse to produce unsupported certainty;
- cite the source record or document used for important claims;
- preserve the model’s numerical output instead of recalculating it informally;
- include model and data timestamps;
- avoid external side effects in the first version.

### 15.6 Prompt structure

```text
SYSTEM ROLE
You are an urban analytics assistant. You provide evidence-grounded summaries.

TRUST RULES
Use only retrieved evidence and tool results. Do not invent missing values.
Clearly separate observations, forecasts, simulations, and hypotheses.

CONTEXT
- Current time:
- Data freshness:
- Model versions:
- Retrieved evidence:
- Tool results:

TASK
Answer the user's question in a concise format with:
1. direct answer;
2. evidence;
3. uncertainty;
4. limitations;
5. recommended next analytical step.
```

---

## 16. Backend API design

### 16.1 API principles

Use FastAPI with Pydantic models. Keep route handlers thin and put business logic in services. Every endpoint should validate inputs, return typed responses, include a request ID, and expose enough metadata for debugging.

### 16.2 Core endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness and readiness checks |
| `GET` | `/api/v1/zones` | List available zones and geometry metadata |
| `GET` | `/api/v1/status` | Latest system status and data freshness |
| `GET` | `/api/v1/forecasts` | Query forecasts by zone, metric, and horizon |
| `GET` | `/api/v1/alerts` | Query active and historical alerts |
| `GET` | `/api/v1/alerts/{alert_id}` | Return alert details and evidence |
| `GET` | `/api/v1/explanations/{prediction_id}` | Return model explanation and feature metadata |
| `POST` | `/api/v1/simulations` | Run a sandboxed intervention simulation |
| `POST` | `/api/v1/copilot/query` | Ask the grounded AI copilot |
| `GET` | `/api/v1/metrics` | Return high-level model and platform metrics |
| `GET` | `/api/v1/lineage/{entity_id}` | Return source and transformation lineage |

### 16.3 Example forecast response

```json
{
  "zone_id": "zone-12",
  "metric": "trip_count",
  "forecast_for_utc": "2026-08-18T15:00:00Z",
  "prediction": 1250.0,
  "lower_bound": 1080.0,
  "upper_bound": 1420.0,
  "model_name": "xgboost_zone_forecaster",
  "model_version": "forecast-v3",
  "feature_version": "features-v7",
  "data_cutoff_utc": "2026-08-18T14:00:00Z",
  "data_freshness_minutes": 12,
  "quality_status": "usable"
}
```

### 16.4 API error contract

```json
{
  "error": {
    "code": "STALE_DATA",
    "message": "The selected source has not updated within the expected interval.",
    "request_id": "req-123",
    "retryable": false,
    "details": {
      "source": "openaq",
      "last_update_utc": "2026-08-18T12:15:00Z"
    }
  }
}
```

---

## 17. Dashboard design

### 17.1 Main screens

| Screen | Main content |
|---|---|
| Operations overview | Map, current status, active alerts, freshness indicators |
| Forecast explorer | Metric selector, horizon selector, time-series chart, prediction interval |
| Alert center | Severity, status, zone, evidence, acknowledgement workflow |
| Zone detail | Historical trends, neighboring zones, forecasts, data quality |
| Scenario simulator | Intervention parameters, constraints, projected trade-offs |
| Copilot panel | Natural-language questions, evidence cards, model metadata |
| System health | Pipeline latency, data freshness, model drift, API health |

### 17.2 Visual design rules

Use a restrained professional design. Color should communicate severity and not decorate every chart. Provide accessible contrast, labels, legends, hover details, and a text alternative for key map insights. Do not use red and green as the only distinction.

The dashboard must visibly display:

- selected city and time zone;
- last data refresh time;
- forecast horizon;
- model version;
- confidence or uncertainty;
- whether a value is observed, forecast, imputed, or simulated;
- a link to evidence or source metadata.

### 17.3 Suggested frontend stack

Use React with TypeScript, MapLibre or deck.gl for the map, a chart library such as ECharts or Plotly for time series, and WebSockets for live alert updates. The frontend should consume the backend API rather than accessing raw data sources directly.

---

## 18. Streaming architecture

### 18.1 Historical replay

Because public datasets may not provide a continuous live feed for every component, create a stream replayer that reads historical events and emits them according to their original time order or an accelerated clock.

```text
historical Parquet rows
        |
        v
stream replayer
        |
        v
Kafka topic: mobility.events
Kafka topic: air_quality.events
Kafka topic: public_service.events
        |
        v
stream processor
        |
        +--> feature updates
        +--> anomaly detector
        +--> latest-state store
        +--> WebSocket notification
```

The replayer must clearly label data as `replayed=true` so that users understand the demo is a simulation of streaming operation.

### 18.2 Topic design

| Topic | Key | Value |
|---|---|---|
| `mobility.events` | `zone_id` | Mobility event or aggregate |
| `air_quality.events` | `station_id` or `zone_id` | Measurement event |
| `public_service.events` | `event_id` | Incident or service event |
| `urban.alerts` | `zone_id` | Alert record |
| `urban.forecasts` | `zone_id` | Forecast record |
| `dead_letter.events` | source identifier | Invalid or unprocessable event |

### 18.3 Streaming guarantees

Document the delivery model as at-least-once unless the implementation proves stronger guarantees. Make consumers idempotent by using stable event identifiers and processing timestamps. Keep a dead-letter topic for invalid messages and expose counts in the monitoring dashboard.

---

## 19. MLOps design

### 19.1 Experiment tracking

Track the following for every training run:

```text
run_id
commit_sha
dataset_version
feature_version
training_period
validation_period
test_period
model_parameters
random_seed
metrics
artifact_uri
environment_lockfile
```

MLflow can store parameters, metrics, artifacts, and model versions. The exact tool is less important than the discipline of making experiments reproducible.

### 19.2 Model registry stages

Use stages such as:

```text
candidate -> validated -> staging -> production -> archived
```

A model can move to `validated` only when it passes tests for accuracy, data compatibility, latency, and basic quality. A model should not become the default simply because it is newer.

### 19.3 Model card

Each production candidate should have a model card containing:

| Section | Content |
|---|---|
| Intended use | Forecasting or detection task |
| Out-of-scope use | Decisions the model must not make |
| Training data | Sources, time period, aggregation, limitations |
| Features | Feature definitions and cutoff policy |
| Metrics | Baseline comparison and test-period results |
| Uncertainty | Interval or confidence method |
| Failure modes | Missing data, drift, unusual events, spatial bias |
| Monitoring | Metrics and alert thresholds |
| Human oversight | How an analyst reviews outputs |
| Version | Model, code, data, and feature versions |

### 19.4 Drift monitoring

Monitor at least:

- feature distribution drift;
- target or prediction drift;
- missingness drift;
- data freshness drift;
- performance drift when labels become available;
- forecast-interval coverage drift;
- anomaly-rate drift;
- zone-level error differences.

Use Evidently or custom statistical tests. A drift alert should create an investigation task; it should not automatically retrain and deploy a model without review.

### 19.5 Retraining policy

For the portfolio project, implement a documented batch retraining command and a scheduled workflow in simulation. Example policy:

```text
if new labeled data is available
and data quality passes
and performance has degraded beyond threshold
and candidate model passes validation:
    register candidate
    generate comparison report
    require manual approval for promotion
```

---

## 20. Observability

### 20.1 Platform metrics

| Metric | Meaning |
|---|---|
| `ingestion_records_total` | Number of records accepted or rejected |
| `ingestion_lag_seconds` | Delay between source time and ingestion time |
| `pipeline_job_duration_seconds` | Transformation duration |
| `dead_letter_records_total` | Invalid events requiring review |
| `forecast_request_latency_ms` | API inference latency |
| `copilot_tool_call_errors_total` | Tool failures during RAG responses |
| `active_alerts_total` | Number of unresolved alerts |
| `model_prediction_count` | Number of predictions served |
| `feature_missing_rate` | Missingness for model features |
| `data_freshness_minutes` | Age of latest valid source record |

### 20.2 Logs

Use structured JSON logs with:

```text
request_id
trace_id
service_name
route
user_or_session_scope
model_version
zone_id
latency_ms
status
error_code
```

Never write private keys, raw authentication tokens, or unnecessary sensitive values to logs.

### 20.3 Alerting examples

| Alert | Condition |
|---|---|
| Source stale | Freshness exceeds source-specific threshold |
| Pipeline failure | Two consecutive jobs fail |
| Model drift | Drift statistic exceeds documented threshold |
| API degradation | P95 latency exceeds target for a sustained interval |
| Alert flood | Anomaly rate is far above historical range |
| Data-quality regression | Required-field missingness exceeds threshold |

---

## 21. Security and privacy

### 21.1 Security baseline

The local portfolio version can use a simple login or a controlled demo mode. A more complete version may implement OAuth or JWT-based authentication. Regardless of authentication depth, enforce authorization at the API boundary and separate read-only analytics from administrative operations.

### 21.2 Security controls

| Area | Control |
|---|---|
| Secrets | Environment variables or a secret manager; never commit secrets |
| Dependencies | Lock versions and scan dependencies |
| Input validation | Pydantic validation, query limits, file-type checks |
| API protection | Authentication, rate limits, request IDs |
| Database | Least-privilege users and parameterized queries |
| Object storage | Private buckets by default, scoped access |
| LLM tools | Allowlist tools and validate tool arguments |
| Logging | Redact secrets and unnecessary personal data |
| Containers | Non-root user, minimal images, pinned base images |
| Supply chain | Lockfiles, checksums, CI checks, signed releases where possible |

### 21.3 LLM-specific security

Treat retrieved documents and tool outputs as data, not instructions. The copilot must not execute arbitrary code, access unrestricted URLs, or call external systems without explicit authorization. Use an allowlist of tool names and validate every argument.

### 21.4 Privacy principles

Aggregate data early, minimize retained fields, separate operational features from fairness-analysis variables, and document the privacy assumptions. If an identifier is unnecessary for modeling, remove or hash it. Do not include any personal information in screenshots, demos, or logs.

---

## 22. Testing strategy

### 22.1 Test pyramid

| Test type | Examples |
|---|---|
| Unit tests | Feature functions, severity scoring, input validation, coordinate conversion |
| Data tests | Schema, uniqueness, timestamp, range, missingness, freshness |
| Model tests | Input shape, output range, feature cutoff, deterministic inference |
| Integration tests | Ingestion to database, API to model service, broker to processor |
| Contract tests | API response schemas, event schemas, tool schemas |
| End-to-end tests | Ingest fixture data, generate alert, serve dashboard result |
| Load tests | Forecast API throughput, WebSocket updates, query limits |
| Security tests | Authorization, injection resistance, secret scanning |
| Evaluation tests | Time-based holdout, geographic holdout, drift checks |

### 22.2 Data fixtures

Use small deterministic fixture datasets for tests, but do not use them as the research dataset or final performance evidence. Fixture data exists to verify code behavior. Final results must use documented real-world data.

### 22.3 Critical tests

The following tests are especially valuable in interviews:

1. A feature cutoff test that prevents future leakage.
2. A schema compatibility test that detects upstream changes.
3. An idempotency test that processes a duplicate event only once.
4. A stale-data test that prevents silent forecast display.
5. A tool-allowlist test that rejects unauthorized copilot actions.
6. A model-regression test that compares the candidate model with the current version.

---

## 23. Evaluation plan

Evaluate the system at four levels: model quality, platform quality, user trust, and decision usefulness.

### 23.1 Forecasting metrics

| Metric | Interpretation |
|---|---|
| MAE | Average absolute prediction error |
| RMSE | Penalizes larger errors more strongly |
| MAPE or sMAPE | Relative error, used carefully when values approach zero |
| Prediction-interval coverage | Whether the stated interval contains the observed value at the expected rate |
| Baseline lift | Improvement relative to seasonal naive or XGBoost baseline |
| Zone-level error | Whether accuracy varies substantially by area |

### 23.2 Anomaly metrics

| Metric | Interpretation |
|---|---|
| Precision | Fraction of alerts judged relevant |
| Recall | Fraction of known or manually labeled events detected |
| F1 | Balance between precision and recall |
| Detection delay | Time from event onset to alert |
| False-alert rate | Operational burden of incorrect alerts |
| Explanation agreement | Whether reported contributing signals match the detector behavior |

### 23.3 Vision metrics

| Metric | Interpretation |
|---|---|
| IoU | Overlap between predicted and reference segmentation masks |
| F1 | Balance of precision and recall for classes or change detection |
| Pixel accuracy | Overall correct pixel classification, used with class-balance caution |
| Inference latency | Time required to process a tile |
| Robustness | Performance under clouds, seasonal differences, or missing imagery |

### 23.4 RAG and copilot metrics

| Metric | Definition |
|---|---|
| Retrieval Recall@K | Whether relevant evidence appears in the top K retrieved chunks |
| Grounded-answer rate | Fraction of answers supported by retrieved evidence or tool output |
| Citation completeness | Fraction of important claims with evidence references |
| Tool-call accuracy | Whether the correct tool and arguments were selected |
| Abstention quality | Whether the copilot appropriately states “insufficient evidence” |
| Latency | Time from question to final response |

Create a small manually reviewed evaluation set with questions such as:

```text
Which zones have the highest predicted demand in the next three hours?
What evidence supports the alert in zone-12?
Is this an observed measurement or a forecast?
Which zones have stale environmental data?
How does the recommendation change if cost is weighted more heavily?
What limitations should a decision-maker know before using this result?
```

### 23.5 Platform metrics

| Metric | Initial target for the demo |
|---|---:|
| Forecast API P95 latency | Documented target, for example below 500 ms for cached forecasts |
| Dashboard update delay | Documented target, for example below 5 seconds in local replay |
| Pipeline freshness | Visible and source-specific |
| Test coverage | Meaningful coverage of core services, not only a high percentage |
| Reproducibility | One documented command from clean environment to demo |
| Data lineage completeness | Every forecast linked to input, feature, model, and code versions |

Do not publish invented values. Replace targets with measured results after implementation.

---

## 24. Implementation roadmap

### Phase 0: Project definition

**Deliverables:** problem statement, user personas, architecture diagram, repository, decision log, data-source register.

**Exit criteria:** the project has one primary target, one city, one spatial unit, one forecast horizon, and one clearly defined demo scenario.

### Phase 1: Data foundation

**Deliverables:** source extractors, raw object storage, metadata manifests, schema validation, cleaned tables, data-quality report.

**Exit criteria:** a clean development dataset can be recreated from documented source URLs and configuration.

### Phase 2: Analytical baseline

**Deliverables:** exploratory analysis, spatial aggregation, baseline forecasting, initial map and time-series views.

**Exit criteria:** the baseline is evaluated with a time-based split and compared with simple naive methods.

### Phase 3: Forecasting service

**Deliverables:** feature pipeline, trained model, model registry entry, prediction endpoint, uncertainty output.

**Exit criteria:** an API request returns a forecast with model, feature, and data-cutoff metadata.

### Phase 4: Streaming and anomaly detection

**Deliverables:** historical stream replayer, broker topics, stream processor, anomaly detector, alert table, WebSocket notification.

**Exit criteria:** injecting a fixture event creates a visible alert without duplicate processing.

### Phase 5: Geospatial dashboard

**Deliverables:** interactive map, filters, alert center, forecast explorer, zone detail page.

**Exit criteria:** a user can move from map to alert to forecast to evidence without leaving the application.

### Phase 6: Copilot

**Deliverables:** document ingestion, vector index, retrieval service, typed tools, grounded response schema, evaluation set.

**Exit criteria:** the copilot answers known questions with evidence and abstains when required information is absent.

### Phase 7: Optimization and satellite module

**Deliverables:** scenario simulator, objective weights, constraint handling, satellite feature or change-detection pipeline.

**Exit criteria:** the dashboard shows that different assumptions produce different recommendations and that satellite outputs include quality metadata.

### Phase 8: Production polish

**Deliverables:** Docker Compose, CI/CD, monitoring, model card, threat model, runbook, screenshots, demo video, final report.

**Exit criteria:** a reviewer can clone the repository, follow the setup instructions, run the demo, inspect results, and understand limitations.

---

## 25. Recommended repository structure

```text
urbanpulse-ai/
├── README.md
├── LICENSE
├── Makefile
├── pyproject.toml
├── uv.lock
├── .env.example
├── docker-compose.yml
├── apps/
│   ├── api/
│   │   ├── main.py
│   │   ├── routes/
│   │   ├── schemas/
│   │   └── services/
│   └── dashboard/
│       ├── src/
│       └── public/
├── data_platform/
│   ├── ingestion/
│   ├── schemas/
│   ├── transformations/
│   ├── streaming/
│   └── quality/
├── ml/
│   ├── forecasting/
│   ├── anomaly_detection/
│   ├── computer_vision/
│   ├── optimization/
│   ├── training/
│   └── evaluation/
├── llm/
│   ├── retrieval/
│   ├── tools/
│   ├── prompts/
│   ├── guardrails/
│   └── evaluation/
├── infra/
│   ├── docker/
│   ├── terraform/
│   └── kubernetes/
├── configs/
│   ├── development.yaml
│   ├── staging.yaml
│   └── production.yaml
├── notebooks/
│   ├── 01_data_profile.ipynb
│   ├── 02_baseline.ipynb
│   └── 03_error_analysis.ipynb
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   └── e2e/
├── docs/
│   ├── architecture.md
│   ├── data_dictionary.md
│   ├── data_lineage.md
│   ├── model_card.md
│   ├── threat_model.md
│   ├── runbook.md
│   └── decisions/
└── scripts/
    ├── bootstrap.sh
    ├── download_data.py
    ├── run_pipeline.py
    ├── train_model.py
    └── replay_stream.py
```

### 25.1 Code conventions

Use type hints, small functions, explicit configuration, structured logging, and clear module boundaries. Keep notebooks for exploration and move reusable logic into tested Python modules. Use Ruff or an equivalent linter, pytest for testing, and a lockfile for reproducible dependencies.

### 25.2 Configuration example

```yaml
project:
  name: urbanpulse-ai
  city: new_york
  timezone: America/New_York

spatial:
  unit: taxi_zone
  index: h3
  resolution: 9

data:
  mobility_source: nyc_tlc
  air_quality_source: openaq
  aggregation_window: 1h
  raw_bucket: s3://urbanpulse/bronze
  curated_bucket: s3://urbanpulse/silver

models:
  forecasting:
    name: xgboost_zone_forecaster
    horizons_minutes: [60, 180, 360]
  anomaly:
    name: isolation_forest_v1
    alert_threshold: 0.85

services:
  api_url: http://localhost:8000
  dashboard_url: http://localhost:3000
  mlflow_url: http://localhost:5000
```

---

## 26. Local development setup

### 26.1 Prerequisites

Install:

- Python 3.11 or later;
- Docker and Docker Compose;
- Node.js and a package manager;
- Git;
- at least one database client or SQL interface;
- access credentials only where a source requires them.

### 26.2 Setup sequence

```bash
git clone https://github.com/YOUR_USERNAME/urbanpulse-ai.git
cd urbanpulse-ai
cp .env.example .env

# Start infrastructure services.
docker compose up -d postgres minio redpanda mlflow opensearch

# Install Python dependencies.
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Prepare the database and download a small development dataset.
make db-init
make data-dev

# Train the baseline.
make train-baseline

# Start the API and dashboard.
make api
make dashboard
```

The real repository should provide a single documented command such as `make demo` after the first setup. The command should load a small fixture or previously downloaded development dataset and start the complete user-facing flow.

### 26.3 Environment variables

```text
DATABASE_URL=postgresql://urbanpulse:urbanpulse@localhost:5432/urbanpulse
S3_ENDPOINT=http://localhost:9000
S3_ACCESS_KEY_ID=change-me
S3_SECRET_ACCESS_KEY=change-me
KAFKA_BOOTSTRAP_SERVERS=localhost:19092
MLFLOW_TRACKING_URI=http://localhost:5000
VECTOR_DB_URL=http://localhost:6333
LLM_API_KEY=change-me
LOG_LEVEL=INFO
```

Never commit the real `.env` file. Include `.env.example` with placeholders and document which variables are optional.

---

## 27. CI/CD pipeline

### 27.1 Pull-request checks

Every pull request should run:

```text
format and lint
unit tests
schema and data-contract tests
static type checks
dependency vulnerability scan
secret scan
Docker build
API contract validation
```

### 27.2 Main-branch pipeline

The main branch pipeline should:

1. build versioned containers;
2. run integration tests;
3. publish test reports;
4. create an immutable artifact tag;
5. deploy to a demonstration environment only after validation;
6. record commit SHA and image digest;
7. expose a health-check URL.

### 27.3 Model delivery pipeline

Model training and model deployment should be separate from ordinary application deployment. A model candidate should generate a comparison report. Promotion should require passing tests and an explicit approval step in the portfolio demonstration, even if the approval is simulated.

---

## 28. Demo script for interviews

The demo should last approximately five minutes.

### Minute 1: Context

Explain the problem: heterogeneous urban data is difficult to use operationally because it is delayed, spatially inconsistent, and hard to interpret. State that UrbanPulse creates forecasts and evidence-grounded recommendations.

### Minute 2: Live data path

Open the system-health view and show ingestion freshness. Start the historical stream replayer. Explain that the replay simulates an event-driven data platform using historical public records.

### Minute 3: Detection and prediction

Inject or replay an unusual event. Show the alert appearing on the map. Open the zone detail page and show the forecast, confidence interval, baseline comparison, and model version.

### Minute 4: AI copilot

Ask the copilot why the zone is at risk. Show the retrieved evidence, tool calls, timestamps, limitations, and structured response. Ask a question that cannot be answered and demonstrate a responsible abstention.

### Minute 5: Scenario simulation

Change the cost or fairness weight. Run the simulator and show that the recommended intervention changes. End by explaining the architecture, measured metrics, and known limitations.

---

## 29. Documentation requirements

The repository should include the following documents:

| Document | Purpose |
|---|---|
| `README.md` | Short project explanation and quick start |
| `docs/architecture.md` | System components and data flow |
| `docs/data_dictionary.md` | Tables, fields, units, and quality rules |
| `docs/data_lineage.md` | Source-to-feature-to-model traceability |
| `docs/model_card.md` | Intended use, evaluation, risks, and limitations |
| `docs/threat_model.md` | Security threats and mitigations |
| `docs/runbook.md` | How to handle stale data, failed pipelines, and drift |
| `docs/evaluation.md` | Experimental setup and results |
| `docs/decisions/` | Architecture decision records |
| `docs/limitations.md` | What the system does not claim |

### 29.1 Architecture decision records

Write short records for decisions such as:

- Why Parquet and object storage were selected.
- Why PostGIS is used for serving spatial queries.
- Why a historical stream replayer is used for the demo.
- Why XGBoost is the baseline.
- Why a graph model is or is not included.
- Why the copilot is read-only and sandboxed.
- Why the system uses aggregation rather than individual tracking.

Each record should include context, decision, alternatives, consequences, and review date.

---

## 30. Risks and mitigations

| Risk | Consequence | Mitigation |
|---|---|---|
| Too many technologies | Incomplete and fragile project | Build the MVP first and add advanced modules afterward |
| Dataset download is too large | Slow or expensive development | Start with a small period and document scalable paths |
| Data schema changes | Broken ingestion | Contracts, manifests, versioned adapters, and quarantine tables |
| Missing measurements | Misleading forecasts | Freshness indicators, imputation flags, and uncertainty |
| Spatial bias | Uneven model performance | Zone-level error analysis and transparent limitations |
| False anomaly alerts | Loss of user trust | Layered detection, severity calibration, and feedback workflow |
| LLM hallucination | Incorrect explanation | RAG, typed tools, evidence requirements, and abstention |
| Satellite complexity | Schedule overrun | Make the vision module optional and use precomputed features first |
| Infrastructure complexity | Time spent on setup | Docker Compose for local reproducibility and clear runbooks |
| Unsupported causal claims | Misleading recommendations | Label optimization as simulation and document assumptions |
| Secret leakage | Security incident | Secret scanning, `.env.example`, and least privilege |

---

## 31. Definition of done

UrbanPulse is ready for portfolio presentation when:

- the repository can be cloned and started from documented instructions;
- the data source register lists official URLs, periods, and limitations;
- raw data is preserved and transformations are reproducible;
- data-quality checks produce stored reports;
- a baseline and advanced model are compared on a time-based holdout;
- predictions include model, feature, and data-cutoff metadata;
- the streaming replay produces alerts without duplicate processing;
- the dashboard displays maps, forecasts, alerts, uncertainty, and freshness;
- the copilot cites evidence and abstains when evidence is insufficient;
- the optimization module is clearly labeled as a simulation;
- tests cover critical data, model, API, and security behavior;
- monitoring shows pipeline, API, data, and model health;
- documentation explains limitations and responsible use;
- the final demo is reproducible and does not depend on hidden manual steps.

---

## 32. CV and LinkedIn presentation

### 32.1 CV project title

**UrbanPulse AI — Real-Time Multimodal Urban Intelligence and Resilience Platform**

### 32.2 CV description

> Built an end-to-end AI and big-data platform that ingests mobility, air-quality, public-service, and satellite data through batch and streaming pipelines; implemented geospatial feature engineering, multi-horizon forecasting, anomaly detection, computer-vision analysis, constrained intervention simulation, and an evidence-grounded LLM copilot; deployed typed prediction APIs and a real-time geospatial dashboard with experiment tracking, data-quality validation, model monitoring, Docker, and CI/CD.

### 32.3 Measurable CV version

Replace placeholders only after measuring the results:

> Developed a streaming geospatial analytics platform processing **[X] events per day** across **[Y] geographic zones**; improved forecasting MAE by **[Z]%** over a seasonal-naive baseline, achieved **[A] F1** on anomaly detection, and served cached forecasts at **[B] ms P95 latency** with complete data and model lineage.

### 32.4 Skills section

```text
Python, SQL, TypeScript, Apache Spark, Kafka/Redpanda, Parquet, Apache Iceberg,
PostgreSQL, PostGIS, DuckDB, Polars, PyTorch, XGBoost, scikit-learn,
Temporal Forecasting, Graph Neural Networks, Computer Vision, Remote Sensing,
RAG, LLM Tool Calling, Vector Search, FastAPI, React, MapLibre, MLflow,
Evidently, Prometheus, Grafana, Docker, Terraform, CI/CD, Data Quality,
MLOps, Geospatial Analytics, Responsible AI, Model Evaluation
```

### 32.5 LinkedIn summary

> I built UrbanPulse AI, a production-style urban intelligence platform combining streaming data engineering, geospatial analytics, forecasting, anomaly detection, satellite-image analysis, constrained decision simulation, and an evidence-grounded LLM copilot. The project focuses on complete AI-system engineering: reproducible data pipelines, model evaluation, uncertainty, monitoring, API serving, and responsible use.

---

## 33. Interview talking points

### Why did you choose this project?

The project demonstrates that AI engineering is not only model training. Real systems require data contracts, streaming, spatial representation, serving, evaluation, monitoring, and human-readable explanations.

### Why did you start with XGBoost?

It provides a strong, fast, interpretable baseline for structured time-series features. An advanced neural or graph model should be accepted only if it improves a carefully defined holdout evaluation.

### Why use a graph model?

Urban zones influence one another through geographic adjacency and mobility flows. A graph representation gives the model a structured way to represent relationships that ordinary independent zone models may ignore.

### How do you prevent leakage?

Every feature has a cutoff timestamp. Training, validation, and test data are separated by time. A test verifies that no feature record occurs after the forecast cutoff.

### How do you handle stale data?

The pipeline records freshness and quality status. The API returns a stale-data warning or refuses to display a high-confidence result when required inputs are outside their freshness policy.

### How do you control hallucinations in the copilot?

The copilot uses retrieval and typed read-only tools. It must cite evidence, include timestamps, distinguish forecasts from observations, and abstain when the evidence is insufficient.

### Does the intervention engine prove causality?

No. The first version is a constrained simulation based on historical patterns and explicit assumptions. The interface labels it as a simulation and does not present it as a causal estimate.

### How would you deploy this in production?

The components would be containerized and deployed with managed object storage, a scalable stream broker, a distributed processing layer, managed PostgreSQL/PostGIS, a model registry, observability, access control, and an approval-based model promotion workflow.

---

## 34. Future extensions

After the professional release, possible extensions include:

- multi-city transfer learning;
- federated or privacy-preserving learning for distributed city data;
- online learning with explicit rollback;
- active-learning workflows for analyst feedback;
- causal inference for intervention evaluation;
- graph-based public-transport routing;
- multimodal document and image search;
- digital-twin simulation with scenario comparison;
- real-time satellite tasking where available;
- cost-aware inference and model routing;
- multilingual copilot responses;
- accessibility-focused dashboard modes;
- formal data contracts between independent teams.

These should be added only when the core platform is stable and the extension can be evaluated.

---

## 35. Final recommendation

Build the project in this order:

1. **Data foundation:** mobility and air-quality ingestion, storage, quality checks, and zone aggregation.
2. **ML foundation:** naive baseline, XGBoost forecast, anomaly detector, and evaluation report.
3. **Product foundation:** FastAPI, PostGIS, map dashboard, forecasts, alerts, and freshness indicators.
4. **Production foundation:** Kafka or Redpanda replay, Spark processing, MLflow, monitoring, and tests.
5. **AI foundation:** RAG copilot with typed tools, evidence, uncertainty, and abstention.
6. **Advanced foundation:** satellite features, graph forecasting, and intervention simulation.

The most important portfolio principle is **depth over buzzwords**. A complete, reproducible MVP with honest evaluation is more impressive than an unfinished system containing every current AI technology.

---

## References

[1]: https://opendata.cityofnewyork.us/ "NYC Open Data — Open Data for All New Yorkers"

[2]: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page "NYC Taxi & Limousine Commission — TLC Trip Record Data"

[3]: https://openaq.org/ "OpenAQ — Open Air Quality Data"

[4]: https://documentation.dataspace.copernicus.eu/APIs.html "Copernicus Data Space Ecosystem — APIs"

---

## Document metadata

| Field | Value |
|---|---|
| Document | UrbanPulse AI Project Specification |
| Format | Markdown |
| Intended audience | AI-engineering recruiters, technical interviewers, collaborators, and portfolio reviewers |
| Project maturity | Detailed implementation blueprint |
| Recommended first release | Professional MVP with forecasting, streaming alerts, dashboard, and grounded copilot |
| Author | Project owner |
| Status | Ready for implementation planning |
