"""Decision engine: kind inference, constraint application, rationale."""

from __future__ import annotations

from urbanpulse.decision.engine import (
    Constraints,
    DecisionEngine,
    effectiveness,
    infer_anomaly_kind,
)
from urbanpulse.decision.interventions import CATALOG, candidates_for


def _alert(reason, severity="high", zone="TZ-229", alert_id="AL-X"):
    return {"alert_id": alert_id, "zone_id": zone, "severity": severity, "reason": reason}


def test_kind_inference():
    assert (
        infer_anomaly_kind(_alert("trip volume spike: observed 900 vs expected 300"))
        == "mobility_spike"
    )
    assert (
        infer_anomaly_kind(_alert("trip volume collapse: observed 10 vs expected 300"))
        == "mobility_collapse"
    )
    assert infer_anomaly_kind(_alert("PM2.5 elevated")) == "pollution_episode"
    assert infer_anomaly_kind(_alert("311 service surge detected")) == "service_burst"
    assert infer_anomaly_kind(_alert("unknown anomaly")) == "mobility_spike"  # conservative default


def test_candidates_filter_by_kind():
    names = {iv.name for iv in candidates_for("pollution_episode")}
    assert names == {"aq_advisory", "street_cleaning"}


def test_effectiveness_bounded_and_severity_weighted():
    iv = CATALOG["transit_surge"]
    lo = effectiveness(iv, "low")
    hi = effectiveness(iv, "critical")
    assert 0 <= lo <= 1.25 and 0 <= hi <= 1.25
    assert hi > lo


def test_budget_constraint_rejects_over_budget():
    engine = DecisionEngine(Constraints(budget_usd=1000.0, min_effectiveness=0.0))
    plans = engine.recommend([_alert("trip volume spike")])
    plan = plans[0]
    assert plan["total_cost_usd"] <= 1000.0
    assert any("over remaining budget" in r["rejection_reasons"] for r in plan["rejected"])


def test_max_interventions_and_quota():
    engine = DecisionEngine(
        Constraints(
            budget_usd=1e9, min_effectiveness=0.0, max_interventions=2, max_per_zone_per_day=1
        )
    )
    plans = engine.recommend(
        [
            _alert("trip volume spike", zone="TZ-229", alert_id="A1"),
            _alert("trip volume spike", zone="TZ-229", alert_id="A2"),
        ]
    )
    assert len(plans[0]["recommendations"]) <= 1  # per-zone quota
    assert len(plans[1]["recommendations"]) == 0  # quota exhausted
    assert any(
        "per-zone daily quota exhausted" in r["rejection_reasons"] for r in plans[1]["rejected"]
    )


def test_min_effectiveness_filters():
    engine = DecisionEngine(Constraints(min_effectiveness=10.0))  # impossibly high
    plans = engine.recommend([_alert("trip volume spike")])
    assert plans[0]["recommendations"] == []
    assert all(r["rejection_reasons"] for r in plans[0]["rejected"])


def test_rationale_present():
    engine = DecisionEngine(Constraints(min_effectiveness=0.0))
    plan = engine.recommend([_alert("trip volume spike")])[0]
    assert plan["recommendations"]
    rec = plan["recommendations"][0]
    assert "rationale" in rec and rec["rationale"]
    assert rec["intervention"] in CATALOG
