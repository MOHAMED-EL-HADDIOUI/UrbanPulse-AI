"""Historical replayer: replay lakehouse rows as a live event stream.

The demo replays the most recent day of the gold zone-hour table through the
broker at accelerated time, which exercises the exact same code path a real
stream would: the processor never knows the events came from history.
"""

from __future__ import annotations

import logging

import pandas as pd

from urbanpulse.data import lakehouse
from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings
from urbanpulse.stream.broker import TOPIC_ZONE_HOUR, Broker

log = logging.getLogger("urbanpulse.stream.replayer")


def load_replay_window(settings: Settings, hours: int = 24) -> pd.DataFrame:
    """Latest ``hours`` of zone-hour rows from the gold table."""
    gold = lakehouse.read_table(settings.gold_dir, "zone_hour_features_base")
    if gold.empty:
        return gold
    cutoff = gold["window_start_utc"].max() - pd.Timedelta(hours=hours)
    return (
        gold[gold["window_start_utc"] > cutoff]
        .sort_values(["window_start_utc", "zone_id"])
        .reset_index(drop=True)
    )


class HistoricalReplayer:
    """Publishes historical rows to the broker in chronological order."""

    def __init__(self, broker: Broker, settings: Settings = default_settings):
        self.broker = broker
        self.settings = settings

    def replay(self, hours: int = 24) -> int:
        rows = load_replay_window(self.settings, hours=hours)
        if rows.empty:
            log.warning("Nothing to replay: gold table is empty")
            return 0
        count = 0
        for row in rows.itertuples():
            payload = {
                "zone_id": row.zone_id,
                "window_start_utc": pd.Timestamp(row.window_start_utc).isoformat(),
                "trip_count": int(row.trip_count),
                "pm25_mean": float(row.pm25_mean),
                "pm25_flag": getattr(row, "pm25_flag", "measured"),
                "event_count": int(getattr(row, "event_count", 0) or 0),
                "replayed": True,
            }
            self.broker.publish(TOPIC_ZONE_HOUR, key=str(row.zone_id), payload=payload)
            count += 1
        log.info("Replayed %d zone-hour events", count)
        return count
