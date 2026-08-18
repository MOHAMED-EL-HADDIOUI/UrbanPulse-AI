"""Quality suite: blocking vs non-blocking semantics, schema short-circuit."""

from __future__ import annotations

import pandas as pd

from urbanpulse.data.quality import QualitySuite


def _frame():
    return pd.DataFrame(
        {
            "zone_id": ["TZ-001", "TZ-002", "TZ-003"],
            "window_start_utc": pd.date_range("2026-05-01", periods=3, freq="h", tz="UTC"),
            "trip_count": [10.0, 20.0, 30.0],
            "lat": [40.7, 40.8, 40.9],
            "lon": [-74.0, -73.9, -73.8],
        }
    )


def test_clean_frame_passes():
    rep = QualitySuite("t").run(
        _frame(),
        required_columns=["zone_id", "window_start_utc", "trip_count"],
        non_negative=["trip_count"],
        unique_keys=["zone_id", "window_start_utc"],
        timestamp_col="window_start_utc",
    )
    assert rep.ok


def test_negative_value_is_blocking_fail():
    df = _frame()
    df.loc[0, "trip_count"] = -5
    rep = QualitySuite("t").run(df, non_negative=["trip_count"])
    assert not rep.ok
    failing = [r for r in rep.results if r.status == "fail"]
    assert failing and failing[0].blocking


def test_missing_column_short_circuits():
    df = _frame().drop(columns=["trip_count"])
    rep = QualitySuite("t").run(
        df,
        required_columns=["zone_id", "trip_count"],
        non_negative=["trip_count"],  # would error if run; must not be
    )
    assert not rep.ok
    assert [r.name for r in rep.results] == ["schema"]


def test_duplicate_keys_fail():
    df = _frame()
    df.loc[2, "zone_id"] = "TZ-001"
    df.loc[2, "window_start_utc"] = df.loc[0, "window_start_utc"]  # duplicate key pair
    rep = QualitySuite("t").run(df, unique_keys=["zone_id", "window_start_utc"])
    assert not rep.ok


def test_spatial_invalid_is_nonblocking_warning():
    df = _frame()
    df.loc[0, "lat"] = 95.0
    rep = QualitySuite("t").run(df, lat_col="lat", lon_col="lon")
    assert rep.ok  # warning only
    warns = [r for r in rep.results if r.status == "warn"]
    assert any(r.name == "spatial_validity" for r in warns)


def test_freshness_warns_on_stale_data():
    df = _frame()
    as_of = pd.Timestamp("2026-05-05", tz="UTC")
    rep = QualitySuite("t").run(
        df,
        timestamp_col="window_start_utc",
        freshness_limit_minutes=60,
        as_of_utc=as_of.to_pydatetime(),
    )
    assert rep.ok
    assert any(r.name == "freshness" and r.status == "warn" for r in rep.results)


def test_allowed_values_blocking():
    df = _frame()
    df["pollutant"] = ["pm25", "o3", "pm25"]
    rep = QualitySuite("t").run(df, allowed_values={"pollutant": {"pm25", "no2"}})
    assert not rep.ok


def test_report_json_roundtrip(tmp_path):
    rep = QualitySuite("t").run(_frame(), required_columns=["zone_id"])
    out = tmp_path / "q.json"
    rep.to_json(out)
    import json

    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["table"] == "t"
    assert payload["ok"] is True
