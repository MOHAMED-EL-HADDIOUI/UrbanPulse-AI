#!/usr/bin/env python3
"""Download/pre-cache external source data (optional; offline-safe).

Usage:
    python scripts/download_data.py

When ``TLC_PARQUET_BASE_URL`` / ``OPENAQ_BASE_URL`` are configured this pulls
real NYC TLC + OpenAQ data; otherwise it reports that the platform will run
on the deterministic synthetic generator and shows what to set.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from urbanpulse.data.ingestion import openaq as openaq_adapter  # noqa: E402
from urbanpulse.data.ingestion import tlc as tlc_adapter  # noqa: E402
from urbanpulse.settings import settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )

    settings.ensure_dirs()
    got_any = False

    if settings.tlc_parquet_base_url:
        mobility = tlc_adapter.download_and_aggregate(settings)
        if mobility is not None:
            print(f"TLC mobility: {len(mobility)} zone-hour rows")
            got_any = True
        else:
            print("TLC mobility: adapter returned nothing (network unavailable?)")
    else:
        print("TLC: TLC_PARQUET_BASE_URL not set — synthetic mobility will be used")

    if settings.openaq_base_url or settings.openaq_api_key:
        aq = openaq_adapter.download_and_snap(settings)
        if aq is not None:
            print(f"OpenAQ: {len(aq[0])} measurements, {len(aq[1])} zone-hour rows")
            got_any = True
        else:
            print("OpenAQ: adapter returned nothing (network/credentials?)")
    else:
        print("OpenAQ: OPENAQ_BASE_URL/OPENAQ_API_KEY not set — synthetic AQ used")

    if not got_any:
        print(
            "\nOffline mode confirmed. Run scripts/run_pipeline.py to generate "
            "the deterministic synthetic dataset (seed 42)."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
