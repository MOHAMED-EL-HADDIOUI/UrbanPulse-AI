"""Alert engine: severity tiers, run merging, persistence dedup, ground truth."""

from __future__ import annotations

import pandas as pd

from urbanpulse.anomaly.alerts import AlertEngine, severity_of


def test_severity_tiers():
    assert severity_of(0.95) == "critical"
    assert severity_of(0.9) == "critical"
    assert severity_of(0.8) == "high"
    assert severity_of(0.6) == "medium"
    assert severity_of(0.59) == "low"


def _scored(rows):
    df = pd.DataFrame(
        rows, columns=["zone_id", "window_start_utc", "anomaly_score", "anomaly_reason"]
    )
    df["window_start_utc"] = pd.to_datetime(df["window_start_utc"], utc=True)
    return df


def test_threshold_and_merge(tmp_settings):
    engine = AlertEngine(tmp_settings)
    base = pd.Timestamp("2026-05-10 12:00", tz="UTC")
    df = _scored(
        [
            ("TZ-001", base, 0.95, "trip volume spike: z=4.1"),
            ("TZ-001", base + pd.Timedelta(hours=1), 0.85, "trip volume spike: z=3.5"),
            ("TZ-001", base + pd.Timedelta(hours=3), 0.91, "trip volume spike: z=4.0"),  # gap > 1h
            ("TZ-001", base, 0.70, "below threshold"),  # filtered
        ]
    )
    alerts = engine.to_alerts(df)
    assert len(alerts) == 2
    a0, a1 = alerts.iloc[0], alerts.iloc[1]
    assert a0["alert_id"] == f"AL-TZ-001-{base:%Y%m%d%H%M}"
    assert a0["peak_score"] == 0.95
    assert a0["severity"] == "critical"
    # merged run ends 1h after the last contiguous hour
    assert a0["end_utc"] == (base + pd.Timedelta(hours=2)).isoformat()
    assert a1["peak_score"] == 0.91


def test_empty_when_below_threshold(tmp_settings):
    engine = AlertEngine(tmp_settings)
    alerts = engine.to_alerts(_scored([("TZ-001", pd.Timestamp("2026-05-10", tz="UTC"), 0.5, "")]))
    assert alerts.empty
    assert list(alerts.columns) == [
        "alert_id",
        "zone_id",
        "start_utc",
        "end_utc",
        "peak_score",
        "severity",
        "reason",
    ]


def test_persist_dedupes(tmp_settings):
    engine = AlertEngine(tmp_settings)
    alerts = engine.to_alerts(
        _scored(
            [
                ("TZ-002", pd.Timestamp("2026-05-11 08:00", tz="UTC"), 0.9, "spike"),
            ]
        )
    )
    assert engine.persist(alerts) == 1
    assert engine.persist(alerts) == 0  # same alert_id -> skipped
    recent = engine.recent()
    assert len(recent) == 1
    assert recent[0]["alert_id"].startswith("AL-TZ-002-")
    assert "emitted_at_utc" in recent[0]


def test_recent_limit_order(tmp_settings):
    engine = AlertEngine(tmp_settings)
    rows = [
        ("TZ-003", pd.Timestamp("2026-05-11 01:00", tz="UTC"), 0.9, ""),
        ("TZ-003", pd.Timestamp("2026-05-12 01:00", tz="UTC"), 0.9, ""),
        ("TZ-003", pd.Timestamp("2026-05-13 01:00", tz="UTC"), 0.9, ""),
    ]
    engine.persist(engine.to_alerts(_scored(rows)))
    recent = engine.recent(limit=2)
    assert len(recent) == 2
    assert recent[0]["start_utc"] > recent[1]["start_utc"]  # newest first


def test_ground_truth_evaluation(tmp_settings):
    import json

    events = [
        {
            "kind": "mobility_spike",
            "zone_id": "TZ-005",
            "start_utc": "2026-05-12T10:00:00Z",
            "end_utc": "2026-05-12T12:00:00Z",
            "magnitude": 3.0,
        }
    ]
    tmp_settings.manifests_dir.joinpath("injected_events.json").write_text(
        json.dumps(events), encoding="utf-8"
    )
    engine = AlertEngine(tmp_settings)
    alerts = engine.to_alerts(
        _scored(
            [
                ("TZ-005", pd.Timestamp("2026-05-12 10:00", tz="UTC"), 0.9, "spike"),
                ("TZ-007", pd.Timestamp("2026-05-20 10:00", tz="UTC"), 0.9, "spike"),  # false alarm
            ]
        )
    )
    ev = engine.evaluate_against_ground_truth(alerts)
    assert ev["available"] and ev["n_events"] == 1
    assert ev["recall"] == 1.0
    assert ev["precision"] == 0.5


def test_ground_truth_missing_manifest(tmp_settings):
    ev = AlertEngine(tmp_settings).evaluate_against_ground_truth(pd.DataFrame())
    assert ev["available"] is False
