<div align="center">

<img src="docs/assets/logo.svg" alt="UrbanPulse AI logo" width="160"/>

# UrbanPulse AI

### Real-time multimodal urban intelligence & resilience platform

<p>
  <b>Ingest → Forecast → Detect → Explain → Decide</b><br/>
  One offline-first vertical slice, from raw city data to a grounded decision-support copilot.
</p>

<p>
  <a href="https://github.com/MOHAMED-EL-HADDIOUI/UrbanPulse-AI"><img src="https://img.shields.io/badge/license-MIT-blue" alt="license"/></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.11+-3776AB?logo=python&logoColor=white" alt="python"/></a>
  <a href="docs/architecture.md"><img src="https://img.shields.io/badge/docs-architecture-informational" alt="docs"/></a>
</p>

</div>

---

## 🚀 What it does

UrbanPulse ingests **mobility**, **air-quality**, and **public-service** data, produces
**zone-level quantile forecasts** with calibrated uncertainty, detects **anomalies**,
explains results through a **grounded RAG copilot**, and recommends
**budget-constrained interventions** via a decision engine — all served through a
FastAPI backend with a live dashboard.

The platform runs **fully offline by default** on a deterministic synthetic
generator (seed 42), and transparently switches to real sources (NYC TLC, OpenAQ)
when the corresponding environment variables are set. *Same code paths, same contracts.*

---

## 🧠 Highlights

| | |
|---|---|
| 🗄️ **Medallion lakehouse** | bronze → silver → gold → serving on local Parquet, per-batch manifests + sha256 checksums |
| 🔒 **Leakage-safe features** | 38 features per zone-hour — lags ≥1h, rolling windows, calendar encodings, imputation flags, spatial neighbors |
| 📈 **Quantile forecasting** | XGBoost (5th/50th/95th percentiles) with ridge-quantile fallback, benchmarked against persistence / seasonal-naive / linear baselines |
| 🚨 **Anomaly detection** | Isolation Forest + robust z-scores, severity tiers, alert merging, ground-truth recall on 15 injected events |
| 🤖 **Grounded RAG copilot** | TF-IDF retrieval over `knowledge/`, allowlisted tools, input guardrails, grounding gate, pluggable providers |
| ⚖️ **Decision engine** | intervention catalog, budget/quota constraints, human-readable rationale |
| ⚡ **Streaming layer** | historical replayer, broker abstraction (in-memory or Kafka), idempotent processor + dead-letter queue |
| 🧪 **MLOps** | local experiment tracker, model registry with staging, PSI drift monitoring |

---

## ⚡ Quick start

Python ≥ 3.11. Works with no network and no `.env`.

```bash
pip install -e .                    # core deps (offline-safe)
pip install -e ".[dev,boosting]"    # + xgboost forecaster, pytest, ruff

make demo                          # pipeline → features → train → knowledge → serve
# then open http://127.0.0.1:8000
```

Step by step (each independently re-runnable):

```bash
python scripts/check_env.py             # probe deps + resolved data_dir
python scripts/run_pipeline.py          # ingest -> bronze -> silver -> gold
python scripts/run_features.py          # labeled zone-hour feature set
python scripts/train_models.py          # train, evaluate, register, anomaly pass
python scripts/build_knowledge_index.py # copilot TF-IDF index
python scripts/serve.py --port 8000     # API + dashboard
python scripts/smoke_check.py           # end-to-end health probe
```

Real data (optional): copy `.env.example` to `.env` and set `TLC_PARQUET_BASE_URL`
and/or `OPENAQ_BASE_URL` + `OPENAQ_API_KEY`. Leave them empty to stay offline.

---

## 🧪 Tests

```bash
python -m pytest                 # 119 tests: unit, data, model, contract, e2e
python -m pytest -m "not e2e"    # skip the full-pipeline flow test
make lint                        # ruff check + format check
```

---

## 🔧 Configuration

All settings via environment variables (optionally a `.env`); see `.env.example`.
Key knobs:

| Variable | Default | Effect |
|---|---|---|
| `URBANPULSE_DATA_DIR` | `./data` | root of lakehouse, artifacts, reports |
| `URBANPULSE_SYNTH_SEED` | `42` | synthetic generator seed |
| `URBANPULSE_SYNTH_DAYS` | `45` | synthetic history length |
| `TLC_PARQUET_BASE_URL` | *(empty)* | real TLC data; empty → synthetic |
| `OPENAQ_BASE_URL` / `OPENAQ_API_KEY` | *(empty)* | real air quality; empty → synthetic |
| `COPILOT_PROVIDER` | `rule` | `rule` (offline) or `openai` (compatible endpoint) |
| `KAFKA_BOOTSTRAP_SERVERS` | *(empty)* | real broker; empty → in-memory |
| `MLFLOW_TRACKING_URI` | *(empty)* | MLflow mirror; empty → local JSONL |

---

## 📡 API surface

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/health` | GET | liveness + version |
| `/api/status` | GET | pipeline status |
| `/api/zones` | GET | zone registry |
| `/api/zones/{id}/current` · `/history` · `/forecast` | GET | latest / trailing / quantile forecast |
| `/api/alerts` | GET | active/recent alerts |
| `/api/stream/replay` · `/stream/stats` | POST / GET | replay gold → broker / offsets |
| `/api/models` · `/api/metrics/forecasting` · `/api/drift` | GET | registry / eval / drift |
| `/api/decide` | POST | decision engine |
| `/api/copilot/ask` | POST | grounded RAG |
| `/ws/alerts` | WS | live alert feed |

Interactive docs at `/docs`; dashboard at `/`.

---

## 📚 Documentation

- [docs/architecture.md](docs/architecture.md) — layers, data flow, module map
- [docs/decisions.md](docs/decisions.md) — key design decisions & rationale

---

## 👤 Author

**Mohamed El Haddioui**

[![Portfolio](https://img.shields.io/badge/Portfolio-mohamedelhaddioui.netlify.app-0ea5e9?logo=netlify&logoColor=white)](https://mohamedelhaddioui.netlify.app/)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-mohamed--el--haddioui-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/mohamed-el-haddioui-ba8ba8170/)
[![Email](https://img.shields.io/badge/Email-mohamedelhaddiouioffcile%40gmail.com-EA4335?logo=gmail&logoColor=white)](mailto:mohamedelhaddiouioffcile@gmail.com)

---

## 🔐 Data handling

The platform works on **aggregated zone-hour statistics only**. No trip-level
identifiers are ingested or stored; personal data is aggregated at the earliest
stage. Never commit a real `.env` — no API keys or secrets belong in the repo.
