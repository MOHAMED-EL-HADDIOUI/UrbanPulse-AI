"""Shared test fixtures: isolated Settings + tiny synthetic frames.

Every test that touches the filesystem gets its own ``data_dir`` under
``tmp_path`` so tests never read or write the project ``data/`` directory.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from urbanpulse.settings import Settings
from urbanpulse.zones.registry import load_zones


@pytest.fixture()
def tmp_settings(tmp_path) -> Settings:
    """Isolated Settings pointing at a temp data dir (never the project one)."""
    s = Settings(data_dir=tmp_path / "updata")
    s.ensure_dirs()
    return s


@pytest.fixture(scope="session")
def zone_ids() -> list[str]:
    return list(load_zones().keys())


def make_zone_hours(
    zones: list[str],
    days: int = 10,
    start: str = "2026-05-01",
    seed: int = 7,
) -> pd.DataFrame:
    """Small gold-shaped zone-hour frame: deterministic and leak-free."""
    rng = np.random.default_rng(seed)
    hours = pd.date_range(start, periods=days * 24, freq="h", tz="UTC")
    rows = []
    for zid in zones:
        base = 100 + 50 * (hash(zid) % 5)
        ts = hours.to_numpy()
        hod = hours.hour.to_numpy()
        trips = base + 40 * np.sin(2 * np.pi * hod / 24) + rng.normal(0, 8, len(hours))
        for i, t in enumerate(ts):
            rows.append(
                {
                    "zone_id": zid,
                    "window_start_utc": pd.Timestamp(t),
                    "trip_count": max(float(trips[i]), 0.0),
                    "pm25_mean": float(10 + 3 * np.sin(2 * np.pi * hod[i] / 24) + rng.normal(0, 1)),
                    "pm25_flag": "measured",
                    "event_count": int(rng.integers(0, 3)),
                    "data_age_minutes": 9.0,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture(scope="session")
def gold_frame(zone_ids) -> pd.DataFrame:
    """A compact gold table over the first 6 zones (fast but realistic)."""
    return make_zone_hours(zone_ids[:6], days=12)
