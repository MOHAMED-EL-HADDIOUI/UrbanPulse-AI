#!/usr/bin/env python3
"""Import + wiring smoke check: verifies every module loads and key surfaces exist.

Usage:
    python scripts/smoke_check.py
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

MODULES = [
    "urbanpulse",
    "urbanpulse.settings",
    "urbanpulse.zones.registry",
    "urbanpulse.data.lakehouse",
    "urbanpulse.data.quality",
    "urbanpulse.data.synthetic",
    "urbanpulse.data.pipeline",
    "urbanpulse.data.ingestion.tlc",
    "urbanpulse.data.ingestion.openaq",
    "urbanpulse.features.temporal",
    "urbanpulse.features.spatial",
    "urbanpulse.features.builder",
    "urbanpulse.ml.metrics",
    "urbanpulse.ml.baselines",
    "urbanpulse.ml.quantile",
    "urbanpulse.ml.training",
    "urbanpulse.ml.orchestrate",
    "urbanpulse.anomaly.detector",
    "urbanpulse.anomaly.alerts",
    "urbanpulse.stream.broker",
    "urbanpulse.stream.replayer",
    "urbanpulse.stream.processor",
    "urbanpulse.tracking.experiments",
    "urbanpulse.tracking.registry",
    "urbanpulse.tracking.drift",
    "urbanpulse.decision.interventions",
    "urbanpulse.decision.engine",
    "urbanpulse.llm.knowledge",
    "urbanpulse.llm.tools",
    "urbanpulse.llm.guardrails",
    "urbanpulse.llm.providers",
    "urbanpulse.llm.copilot",
    "urbanpulse.api.deps",
    "urbanpulse.api.app",
]


def main() -> int:
    import time

    failures = []
    for name in MODULES:
        t0 = time.time()
        try:
            importlib.import_module(name)
            print(f"  ok   {name} ({time.time() - t0:.1f}s)", flush=True)
        except Exception as exc:  # noqa: BLE001 - report everything in a smoke check
            print(f"  FAIL {name}: {type(exc).__name__}: {exc}", flush=True)
            failures.append(name)

    print()
    if failures:
        print(f"Smoke check FAILED: {len(failures)} module(s) broken")
        return 1
    print(f"Smoke check passed: {len(MODULES)} modules import cleanly")

    # Spot-check a few key callables exist.
    from urbanpulse.settings import settings
    from urbanpulse.zones.registry import load_zones

    zones = load_zones()
    print(f"Zone registry: {len(zones)} zones for city={settings.city}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
