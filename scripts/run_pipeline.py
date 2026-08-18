#!/usr/bin/env python3
"""Run the UrbanPulse batch data pipeline: ingest -> bronze -> silver -> gold.

Usage:
    python scripts/run_pipeline.py [--force-synthetic]

With no external sources configured the pipeline runs fully offline on the
deterministic synthetic generator (seed 42).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from urbanpulse.data.pipeline import run  # noqa: E402
from urbanpulse.settings import settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force-synthetic",
        action="store_true",
        help="Skip real-source adapters even if configured",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )
    manifest = run(settings, force_synthetic=args.force_synthetic)
    print(json.dumps(manifest, indent=2, default=str))
    ok = all(q.get("ok", False) for q in manifest.get("quality", {}).values())
    print(f"\nPipeline finished — quality gates: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
