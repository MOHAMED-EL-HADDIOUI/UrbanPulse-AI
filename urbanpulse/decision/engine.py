"""Constrained decision engine: recommend interventions for active alerts.

Given alerts, the engine (1) infers the anomaly kind, (2) filters the
intervention catalog to applicable candidates, (3) scores each candidate by
expected effectiveness, and (4) selects the subset that maximizes effect under
explicit constraints (budget, max deployments, per-zone quotas, minimum
effectiveness). Selection is greedy on effect-per-dollar after filtering -
small candidate sets make this near-optimal and fully explainable; every
rejected candidate is reported with the reason it was excluded.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from urbanpulse.decision.interventions import Intervention, candidates_for

log = logging.getLogger("urbanpulse.decision")

_SEVERITY_WEIGHT = {"critical": 1.25, "high": 1.1, "medium": 1.0, "low": 0.8}


@dataclass(frozen=True)
class Constraints:
    budget_usd: float = 20_000.0
    max_interventions: int = 3
    min_effectiveness: float = 0.5
    max_per_zone_per_day: int = 1


def infer_anomaly_kind(alert: dict) -> str:
    """Map an alert's reason text to an anomaly kind from the catalog."""
    reason = str(alert.get("reason", "")).lower()
    if "trip volume" in reason and "collapse" in reason:
        return "mobility_collapse"
    if "trip volume" in reason and "spike" in reason:
        return "mobility_spike"
    if "pm2.5" in reason or "pm25" in reason or "pollution" in reason:
        return "pollution_episode"
    if "service" in reason or "311" in reason:
        return "service_burst"
    return "mobility_spike"  # conservative default: treat outliers as mobility


def effectiveness(iv: Intervention, severity: str) -> float:
    """Heuristic 0..1 score: base effect scaled by severity and delay."""
    base = min(iv.effect_pct / 0.15, 1.0)  # 15%+ effect caps at 1.0
    delay_penalty = max(0.6, 1.0 - iv.deployment_delay_minutes / 240.0)
    return round(base * _SEVERITY_WEIGHT.get(severity, 1.0) * delay_penalty, 3)


class DecisionEngine:
    def __init__(self, constraints: Constraints | None = None):
        self.constraints = constraints or Constraints()

    def recommend_for_alert(self, alert: dict) -> dict:
        """Score all applicable interventions for one alert."""
        kind = infer_anomaly_kind(alert)
        severity = alert.get("severity", "medium")
        candidates = candidates_for(kind)
        scored = [
            {
                "intervention": iv.name,
                "label": iv.label,
                "effectiveness": effectiveness(iv, severity),
                "cost_usd": iv.unit_cost_usd,
                "deployment_delay_minutes": iv.deployment_delay_minutes,
                "duration_hours": iv.duration_hours,
                "expected_effect_pct": iv.effect_pct,
                "direction": iv.direction,
                "target_metric": iv.target_metric,
                "assumptions": iv.assumptions,
            }
            for iv in candidates
        ]
        scored.sort(key=lambda s: s["effectiveness"], reverse=True)
        return {"alert": alert, "anomaly_kind": kind, "candidates": scored}

    def _select(
        self,
        candidates: list[dict],
        alert: dict,
        zone_quota_left: int,
    ) -> tuple[list[dict], list[dict]]:
        """Apply constraints; returns (selected, rejected-with-reason)."""
        c = self.constraints
        selected, rejected = [], []
        budget_left = c.budget_usd
        for cand in candidates:
            reasons = []
            if len(selected) >= c.max_interventions:
                reasons.append("max_interventions reached")
            if zone_quota_left <= 0:
                reasons.append("per-zone daily quota exhausted")
            if cand["cost_usd"] > budget_left:
                reasons.append("over remaining budget")
            if cand["effectiveness"] < c.min_effectiveness:
                reasons.append("below minimum effectiveness")
            if reasons:
                rejected.append({**cand, "rejection_reasons": reasons})
            else:
                selected.append({**cand, "rationale": self._rationale(cand, alert)})
                budget_left -= cand["cost_usd"]
                zone_quota_left -= 1
        return selected, rejected

    @staticmethod
    def _rationale(cand: dict, alert: dict) -> str:
        return (
            f"{cand['label']} targets {cand['target_metric']} "
            f"(expected {cand['direction']} ~{cand['expected_effect_pct']:.0%}) "
            f"for {alert.get('severity', 'medium')} {alert.get('reason', 'anomaly')}; "
            f"effectiveness {cand['effectiveness']:.2f} at ${cand['cost_usd']:.0f}."
        )

    def recommend(self, alerts: list[dict]) -> list[dict]:
        """Produce constrained recommendations for each alert."""
        plans = []
        zone_usage: dict[str, int] = {}
        for alert in alerts:
            scored = self.recommend_for_alert(alert)
            zone_id = str(alert.get("zone_id"))
            quota_left = self.constraints.max_per_zone_per_day - zone_usage.get(zone_id, 0)
            selected, rejected = self._select(scored["candidates"], alert, quota_left)
            zone_usage[zone_id] = zone_usage.get(zone_id, 0) + len(selected)
            plans.append(
                {
                    "alert_id": alert.get("alert_id"),
                    "zone_id": alert.get("zone_id"),
                    "anomaly_kind": scored["anomaly_kind"],
                    "constraints": {
                        "budget_usd": self.constraints.budget_usd,
                        "max_interventions": self.constraints.max_interventions,
                        "min_effectiveness": self.constraints.min_effectiveness,
                    },
                    "recommendations": selected,
                    "rejected": rejected,
                    "total_cost_usd": sum(s["cost_usd"] for s in selected),
                }
            )
        return plans
