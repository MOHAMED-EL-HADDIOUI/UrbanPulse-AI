# UrbanPulse AI — reproducible end-to-end workflow.
# Every target is offline-safe: with no .env, everything runs on the
# deterministic synthetic generator (seed 42).

PY ?= python
PORT ?= 8000

.PHONY: install install-dev pipeline train features knowledge serve demo test lint clean

## install: install the package (editable) with core deps
install:
	$(PY) -m pip install -e .

## install-dev: editable install with dev + optional boosting extras
install-dev:
	$(PY) -m pip install -e ".[dev,boosting]"

## pipeline: ingest -> bronze -> silver -> gold (+ quality gates + manifest)
pipeline:
	$(PY) scripts/run_pipeline.py

## train: build features, train/eval models, register, anomaly pass, drift
train:
	$(PY) scripts/train_models.py

## features: build + persist the labeled zone-hour feature set only
features:
	$(PY) scripts/run_features.py

## knowledge: (re)build the TF-IDF knowledge index for the copilot
knowledge:
	$(PY) scripts/build_knowledge_index.py

## serve: run the API + dashboard
serve:
	$(PY) scripts/serve.py --port $(PORT)

## demo: full offline demo — pipeline -> features -> train -> knowledge -> serve
demo: pipeline features train knowledge serve

## test: run the test suite
test:
	$(PY) -m pytest

## lint: ruff check + format diff
lint:
	$(PY) -m ruff check urbanpulse scripts tests
	$(PY) -m ruff format --check urbanpulse scripts tests

## clean: remove generated data + artifacts (keeps source)
clean:
	rm -rf data/
	rm -rf .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
