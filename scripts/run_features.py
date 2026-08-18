#!/usr/bin/env python3
"""Build and persist the labeled zone-hour feature set (serving layer).

Usage:
    python scripts/run_features.py

Reads the gold table, adds temporal/spatial/cross-domain features and
multi-horizon labels, writes ``serving/zone_hour_features_labeled`` plus
``manifests/feature_meta.json``.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from urbanpulse.features.builder import build_training_dataset  # noqa: E402
from urbanpulse.settings import settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )
    fs = build_training_dataset(settings, write=True)
    meta = {k: v for k, v in fs.meta.items() if k != "null_rate"}
    print(json.dumps(meta, indent=2, default=str))
    print(
        f"\nFeature set ready: {fs.meta['rows']} rows, "
        f"{len(fs.feature_columns)} features, labels={fs.label_columns}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
