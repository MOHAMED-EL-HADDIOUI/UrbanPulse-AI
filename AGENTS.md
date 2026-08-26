# AGENTS.md

Guidance for AI coding agents. Deeper detail: `README.md`, `docs/architecture.md`, `docs/decisions.md` (ADRs), `.env.example` (all config knobs).

## What this is

Python 3.11+ urban-intelligence platform: ingests mobility / air-quality / service data into a local Parquet medallion lakehouse (bronze → silver → gold → serving), trains zone-hour quantile forecasts with calibrated uncertainty, detects anomalies, explains via grounded RAG copilot, and recommends budget-constrained interventions. Served by FastAPI + static dashboard.

## Core invariant: offline-by-default

With no `.env` and no network, the whole vertical slice runs on deterministic synthetic generator (seed 42). Real adapters (NYC TLC, OpenAQ) activate only when env vars are set — same code paths, same contracts.

- Every new ingestion path needs a synthetic fallback.
- Every optional infra (Kafka, MLflow, LLM endpoint, XGBoost) keeps a local fallback so minimal install still works.
- Never commit a real `.env`. Ingest/store aggregated zone-hour statistics only — no trip-level identifiers.

## Commands

```bash
pip install -e ".[dev,boosting]"   # 3.11+ required; boosting adds xgboost, dev adds pytest/ruff/mypy
python -m pytest                   # ~160 tests: unit + data + model + contract + ui + e2e
python -m pytest -m "not e2e"      # skip slow full-pipeline test (CI does this first)
python -m pytest --cov --ignore=tests/e2e  # CI coverage gate at 82% (pyproject.toml:56)
python -m pytest tests/model/test_split.py -k chronological  # single test
make lint                          # ruff check + ruff format --check on urbanpulse scripts tests (line-length 100, E501 ignored)
make coverage                      # pytest --cov --cov-report=term-missing, fail_under 82
make demo                          # pipeline -> features -> train -> knowledge -> serve (all offline-safe)

# Offline demo — run IN THIS ORDER; each step independently re-runnable:
python scripts/check_env.py              # probe deps + resolved data_dir
python scripts/run_pipeline.py           # ingest -> bronze -> silver -> gold (+ manifests + sha256)
python scripts/run_features.py           # labeled zone-hour features -> serving
python scripts/train_models.py           # train quantile + baselines, register, anomaly pass, drift
python scripts/build_knowledge_index.py  # TF-IDF index from knowledge/
python scripts/serve.py --port 8000      # API + dashboard at http://127.0.0.1:8000
python scripts/smoke_check.py            # end-to-end health probe
```

CI (`.github/workflows/ci.yml:9`): matrix 3.11/3.12, `ruff check` + `ruff format --check`, `pytest --cov --ignore=tests/e2e`, then `pytest tests/e2e -m "not integration"`, then Docker build + `curl /api/health` probe. Docker uses `constraints.txt` (pinned) via `pip install -c constraints.txt`; CI deliberately tests latest compatible versions unpinned.

## Gotchas

- Importing any `urbanpulse` module executes `settings.ensure_dirs()` at import time (`urbanpulse/settings.py:233`) — it creates `data/` tree. Filesystem-touching code/tests must construct isolated `Settings(data_dir=...)`; use `tmp_settings` fixture from `tests/conftest.py:18`, never the project `data/`.
- Config precedence: env vars > `.env` > `configs/development.yaml` (`urbanpulse/settings.py:181`). `.env` loaded via minimal parser at import (`urbanpulse/settings.py:26`).
- API is single-process by design (in-memory broker, `lru_cache` deps, thread-locked registry, file-tailed alerts polling `data/reports/alerts.jsonl` every 2s). Run uvicorn with `workers=1`; scale by running more instances behind a proxy, not more workers. CORS wildcard `*` in `CORS_ORIGINS` raises `ValueError` (`urbanpulse/api/app.py:214`); empty defaults to `http://127.0.0.1:8000,http://localhost:8000`.
- API auth OFF until `URBANPULSE_API_KEYS` is set; then all `/api/*` (except `/api/health`, `/api/ready` — `urbanpulse/api/security.py:32`) and `/ws/alerts` (`?api_key=`) require key via `X-API-Key`/`Authorization: Bearer`/query. Rate limiting is always on for protected routes (per-key when auth on, per-IP otherwise, sliding window 60s — `urbanpulse/api/security.py:40`). `X-Request-ID` added to every response.
- Leakage safety is hard constraint enforced by `tests/model/test_leakage.py`: lags ≥1h, rolling windows end 1h before cutoff (`urbanpulse/features/temporal.py`), forward-shift labels `y_h1/h3/h6` (`urbanpulse/features/builder.py:101`), strictly chronological split (`urbanpulse/features/builder.py:164`), fixed 38-column `FEATURE_COLUMNS` (`urbanpulse/features/builder.py:31`). Breaking any fails tests by design.
- XGBoost renamed quantile objective in v3 (`reg:quantileerror`); `urbanpulse/ml/quantile.py` detects major version. Without xgboost, falls back to ridge + residual quantiles (same interface).
- API dependencies injected through module-level `lru_cache` getters in `urbanpulse/api/deps.py:19`; tests monkeypatch these getters to redirect storage.
- Zones: 56 curated NYC TLC zones (`TZ-{location_id:03d}`) with haversine neighbor graph (1300 m radius, 3-nearest fallback) in `urbanpulse/zones/registry.py`. Spatial features and citywide alert propagation depend on this graph — don't bypass it.
- Lakehouse writes emit per-batch manifests with row counts + sha256 to `data/manifests/` (`urbanpulse/data/lakehouse.py`); gold table is `zone_hour_features_base`, serving table is `zone_hour_features_labeled`.

## Conventions

- Lint targets `urbanpulse scripts tests` only (`Makefile:51`); no `black`, only `ruff`.
- Test layout mirrors data flow: `tests/{unit,data,model,contract,ui,e2e}`. Markers `e2e` (slow offline flow), `integration` (`pyproject.toml:44`). Use `tmp_settings` + `make_zone_hours`/`gold_frame` fixtures for isolation.
- Predictions/recommendations are decision-support only: never issue real actions or claim causality; surface uncertainty, freshness, and limitations.
- `make clean` deletes `data/` — destructive, never run in CI without backup.
