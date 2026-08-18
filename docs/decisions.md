# UrbanPulse AI — Design Decisions

A record of the key architectural and engineering decisions, their context, and
their consequences. Format loosely follows ADR style: context → decision →
consequences.

## D1. Offline-first with a deterministic synthetic generator

**Context.** The platform must be demonstrable and testable without network
access, credentials, or large downloads, yet behave identically when real
sources are wired in.

**Decision.** Every ingestion path has a deterministic synthetic fallback seeded
from `URBANPULSE_SYNTH_SEED` (default 42). The generator produces realistic
seasonality, correlated domains, sensor dropout, and 15 labeled injected
anomalies. Real adapters (TLC, OpenAQ) are selected purely by whether their env
vars are set.

**Consequences.** The full vertical slice runs anywhere, reproducibly — the same
seed yields byte-identical data, which makes tests and demos stable. The cost is
that synthetic data is not real urban signal; results on it demonstrate the
*system*, not urban insight. Switching to real data requires no code change,
only configuration.

## D2. Local Parquet medallion instead of a warehouse/metastore

**Context.** A real deployment would use a lakehouse (Delta/Iceberg) or
warehouse. Pulling in Spark/Iceberg as hard dependencies would bloat install
and break the offline promise.

**Decision.** Implement a lightweight medallion (bronze/silver/gold/serving) on
local Parquet via `pyarrow`, with per-batch JSON manifests (row counts, schema,
sha256 checksums) for lineage and integrity.

**Consequences.** Zero-infrastructure persistence that is still inspectable and
versionable. The trade-off is no ACID/concurrent writes or time travel; those
are the exact properties a Delta/Iceberg integration would restore, and the
`lakehouse.py` boundary is the single seam for that upgrade.

## D3. Leakage-safe feature engineering as a hard constraint

**Context.** Temporal ML on time series is prone to target leakage (features
computed from the future), which inflates offline metrics and collapses in
production.

**Decision.** Enforce leakage safety structurally: all lags are ≥1h; rolling
windows are shifted to end 1h before the cutoff; labels are forward shifts
(`y_h1/h3/h6`); the train/val/test split is strictly chronological so no test
timestamp precedes a training timestamp. Dedicated tests (`test_leakage.py`)
verify each property.

**Consequences.** Slightly lower apparent offline performance than a leaky model,
but metrics are trustworthy and transfer to live inference. The constraints are
verified by tests rather than by convention.

## D4. Quantile regression over point forecasts

**Context.** Operational users need to know *how uncertain* a forecast is, not
just its central value, to size a response.

**Decision.** Train three models (5th/50th/95th percentiles) so every forecast
carries a calibrated interval. Use XGBoost when available; fall back to ridge +
empirical residual quantiles with the identical interface.

**Consequences.** Forecasts are more informative and the interval coverage is a
first-class metric. The fallback keeps XGBoost optional, preserving the minimal
core install. (Note: the XGBoost quantile objective was renamed to
`reg:quantileerror` in v3; `quantile.py` detects the major version and picks the
correct name.)

## D5. Layered anomaly detection with labeled ground truth

**Context.** Pure unsupervised anomaly scores are hard to validate and easy to
over-tune to noise.

**Decision.** Combine an Isolation Forest (on lag/rolling/calendar features)
with robust z-scores into one [0,1] score, then map score → severity tier →
merged, deduplicated alerts. Because the synthetic generator injects 15 labeled
anomalies, the detector's recall/precision can be measured against ground truth.

**Consequences.** Detection is explainable (each alert has a reason string) and
measurable. The ground-truth hook only exists in synthetic mode; real-mode
evaluation relies on the same metrics over operator-labeled incidents.

## D6. Transparent, constraint-based decision engine (no black-box optimizer)

**Context.** Recommending urban interventions has real consequences; a
black-box optimizer is hard to audit and erodes trust.

**Decision.** A small, explicit intervention catalog filtered by anomaly kind,
scored by severity-weighted effectiveness, and bounded by hard constraints
(budget, per-zone quota, max interventions). Every recommendation ships with a
human-readable rationale.

**Consequences.** Outputs are auditable and bounded — the engine can never
exceed budget or quota, and a human can see exactly why a plan was chosen. The
trade-off is that it does not search a large action space; it selects from a
curated set, which is deliberate for safety.

## D7. Grounded RAG copilot with guardrails, not free generation

**Context.** An LLM answering urban-ops questions can hallucinate, leak, or act
on injected instructions.

**Decision.** Gate every request: input screening (prompt injection, action
keywords, out-of-scope), retrieval over a curated `knowledge/` corpus, an
allowlist of read-only tools, and a grounding gate that refuses answers whose
retrieval similarity is below threshold. Answers always cite sources. Default
provider is an offline rule-based extractor; any OpenAI-compatible endpoint is
pluggable.

**Consequences.** The copilot is safe offline and can only say things backed by
the corpus or tool output. The trade-off is lower free-form fluency — the rule
provider is extractive — which is acceptable given the safety guarantees, and an
LLM endpoint can be enabled when available.

## D8. Pluggable infrastructure with graceful local fallbacks

**Context.** Production would use Kafka, MLflow, Spark, and an LLM endpoint.
Making them hard requirements would break the offline slice.

**Decision.** Each is an adapter behind a narrow interface with a local
fallback: in-memory broker (Kafka optional), JSONL experiment store (MLflow
optional), local Parquet lakehouse (Spark optional), rule provider (LLM
optional). Factories degrade gracefully (e.g., Kafka configured but
`kafka-python` not installed → in-memory).

**Consequences.** The core installs and runs with a small dependency set; each
integration is opt-in via env vars and can be adopted independently. The
trade-off is that fallbacks are not production-grade (no durability, no
scale-out) — they are explicitly development stand-ins, documented as such.

## D9. Frozen, path-derived settings as the single config source

**Context.** Config scattered across modules makes testing and isolation hard.

**Decision.** A single frozen `Settings` dataclass loaded from env/`.env`, where
every derived path (lakehouse levels, serving, manifests, artifacts, reports,
vector index) is computed from one `data_dir`.

**Consequences.** Tests isolate cleanly by constructing `Settings(data_dir=...)`
pointing at a temp dir — nothing else needs mocking for storage. The trade-off
is that a module-level singleton runs at import, so code needing a custom root
must construct `Settings` explicitly (the API resolves dependencies through
module-level getters precisely so tests can redirect them).

## D10. Test pyramid mirroring the data→model→API flow

**Context.** The platform's correctness spans data integrity, ML invariants, and
API contracts; unit tests alone cannot catch integration failures.

**Decision.** Organize tests as `unit` (pure logic), `data` (lakehouse +
synthetic + features), `model` (leakage, baselines, quantile, split, detector),
`contract` (FastAPI endpoints against an isolated data dir), and `e2e` (the full
offline flow). API tests monkeypatch the dependency getters so every endpoint is
exercised against a temp lakehouse.

**Consequences.** Regression confidence across all layers; the e2e test is the
executable specification of the offline demo. The cost is a slower e2e suite,
which is why it carries its own marker and can be excluded (`-m "not e2e"`).

## D11. Privacy: aggregate at the earliest stage

**Context.** Urban mobility data can be sensitive; even trip records can
re-identify individuals.

**Decision.** Ingest and store **aggregated zone-hour statistics only**. No
trip-level identifiers are read or retained; personal data is aggregated at the
earliest possible stage; synthetic mode contains no real individuals.

**Consequences.** The platform minimizes privacy surface by construction rather
than by policy. The trade-off is losing trip-granular analyses, which is
consistent with the platform's zone-level mission.
