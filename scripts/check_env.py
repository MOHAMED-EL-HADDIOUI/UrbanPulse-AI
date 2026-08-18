#!/usr/bin/env python3
"""Quick dependency + environment probe."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

for mod in (
    "pandas",
    "pyarrow",
    "sklearn",
    "fastapi",
    "uvicorn",
    "yaml",
    "httpx",
    "requests",
    "numpy",
    "scipy",
):
    try:
        m = importlib.import_module(mod)
        print(f"  ok   {mod} {getattr(m, '__version__', '')}")
    except ImportError as e:
        print(f"  MISS {mod}: {e}")

for mod in ("xgboost", "mlflow", "kafka"):
    try:
        m = importlib.import_module(mod)
        print(f"  opt  {mod} {getattr(m, '__version__', '')}")
    except ImportError:
        print(f"  opt  {mod} not installed (graceful fallback applies)")

from urbanpulse.settings import settings  # noqa: E402  (needs the sys.path setup above)

print(f"\ndata_dir={settings.data_dir}")
print(f"bronze exists={settings.bronze_dir.exists()} gold exists={settings.gold_dir.exists()}")
