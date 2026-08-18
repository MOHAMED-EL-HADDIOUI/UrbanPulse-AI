#!/usr/bin/env python3
"""Serve the UrbanPulse API + dashboard.

Usage:
    python scripts/serve.py [--host 127.0.0.1] [--port 8000] [--reload]

Serves the FastAPI app (API under /api, WebSocket at /ws/alerts) and the
no-build dashboard from static/ at the root.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from urbanpulse.settings import settings  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=settings.api_host)
    parser.add_argument("--port", type=int, default=settings.api_port)
    parser.add_argument("--reload", action="store_true", help="Auto-reload on change")
    args = parser.parse_args()

    import uvicorn

    print(f"UrbanPulse API + dashboard -> http://{args.host}:{args.port}")
    uvicorn.run(
        "urbanpulse.api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=settings.log_level.lower(),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
