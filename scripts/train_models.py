#!/usr/bin/env python3
"""Train + register all UrbanPulse models and run the anomaly pass.

Usage:
    python scripts/train_models.py

Steps: feature build -> chronological split -> baseline + quantile-ensemble
training per horizon -> registry (Staging) + experiment tracking -> anomaly
detection on the test window with ground-truth evaluation -> drift report.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from urbanpulse.ml.orchestrate import run_training_pipeline  # noqa: E402
from urbanpulse.settings import settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )
    report = run_training_pipeline(settings)
    print(json.dumps(report, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
