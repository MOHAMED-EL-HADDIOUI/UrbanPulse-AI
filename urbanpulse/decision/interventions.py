"""Intervention catalog: candidate actions with cost and effect models.

Each intervention is a transparent, parameterized *what-if*: it names the
signal it responds to, its unit cost, its deployment delay, and a bounded
effect model on the target metric. Effects are deliberately conservative and
documented assumptions - the decision engine reports them as estimates, never
as facts.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Intervention:
    name: str
    label: str
    responds_to: tuple[str, ...]  # anomaly kinds it can address
    target_metric: str  # metric it influences
    unit_cost_usd: float  # cost per deployment
    deployment_delay_minutes: int  # time until effect starts
    duration_hours: int  # how long the effect lasts
    effect_pct: float  # expected relative change on target
    direction: str  # "reduce" or "increase"
    max_per_zone_per_day: int = 1
    assumptions: list[str] = field(default_factory=list)


CATALOG: dict[str, Intervention] = {
    "transit_surge": Intervention(
        name="transit_surge",
        label="Surge transit capacity",
        responds_to=("mobility_spike", "congestion"),
        target_metric="trip_count",
        unit_cost_usd=4500.0,
        deployment_delay_minutes=30,
        duration_hours=4,
        effect_pct=0.12,
        direction="increase",
        assumptions=[
            "Assumes spare vehicle capacity is available within 30 minutes.",
            "Effect estimated from historical transit-surge elasticity (~12%).",
        ],
    ),
    "traffic_reroute": Intervention(
        name="traffic_reroute",
        label="Adaptive signal rerouting",
        responds_to=("mobility_spike", "congestion", "mobility_collapse"),
        target_metric="trip_count",
        unit_cost_usd=1200.0,
        deployment_delay_minutes=15,
        duration_hours=3,
        effect_pct=0.08,
        direction="reduce",
        assumptions=[
            "Adaptive signals reduce localized congestion peaks by ~8% on average.",
        ],
    ),
    "aq_advisory": Intervention(
        name="aq_advisory",
        label="Public air-quality advisory",
        responds_to=("pollution_episode",),
        target_metric="pm25_mean",
        unit_cost_usd=300.0,
        deployment_delay_minutes=10,
        duration_hours=12,
        effect_pct=0.05,
        direction="reduce",
        assumptions=[
            "Advisories reduce outdoor activity/exposure, indirectly lowering",
            "local emissions; direct PM2.5 reduction estimated at ~5%.",
        ],
    ),
    "street_cleaning": Intervention(
        name="street_cleaning",
        label="Deploy street-cleaning crews",
        responds_to=("pollution_episode", "service_burst"),
        target_metric="pm25_mean",
        unit_cost_usd=2200.0,
        deployment_delay_minutes=60,
        duration_hours=6,
        effect_pct=0.07,
        direction="reduce",
        assumptions=[
            "Wet sweeping reduces resuspended particulates (~7% locally).",
        ],
    ),
    "service_dispatch": Intervention(
        name="service_dispatch",
        label="Dispatch 311 service response team",
        responds_to=("service_burst",),
        target_metric="event_count",
        unit_cost_usd=1800.0,
        deployment_delay_minutes=45,
        duration_hours=8,
        effect_pct=0.25,
        direction="reduce",
        assumptions=[
            "Dedicated crews clear open-service-request backlogs ~25% faster.",
        ],
    ),
}


def candidates_for(kind: str) -> list[Intervention]:
    return [iv for iv in CATALOG.values() if kind in iv.responds_to]
