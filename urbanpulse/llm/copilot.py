"""Copilot orchestrator: guardrails -> tools -> retrieval -> grounded answer.

Flow for every question:
1. ``screen_input`` (guardrails) refuses injections/out-of-scope requests;
2. allowed questions may trigger **allowlisted read-only tools** when the
   question references live data (forecasts, alerts, metrics, pipeline, drift);
3. TF-IDF retrieval pulls grounding chunks from the knowledge corpus;
4. if nothing relevant is found and no tool produced data, the copilot
   **abstains** rather than guessing;
5. the provider composes the final grounded answer with citations.
"""

from __future__ import annotations

import logging
import re

from urbanpulse.llm.guardrails import require_grounding, screen_input
from urbanpulse.llm.knowledge import KnowledgeIndex
from urbanpulse.llm.providers import make_provider
from urbanpulse.llm.tools import call_tool
from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.llm.copilot")

# intent -> tool(s) to run when the question looks like it wants live data
_INTENT_TOOLS = {
    "forecast": ("get_zone_forecast",),
    "predict": ("get_zone_forecast",),
    "alert": ("get_recent_alerts",),
    "anomal": ("get_recent_alerts",),
    "drift": ("get_drift_report",),
    "metric": ("get_model_metrics",),
    "model": ("get_model_metrics",),
    "pipeline": ("get_pipeline_status",),
    "zone": ("list_zones",),
}

_ZONE_ID_RE = re.compile(r"\bTZ-\d{3}\b")


class Copilot:
    def __init__(self, settings: Settings = default_settings):
        self.settings = settings
        self.index = KnowledgeIndex(settings).build()
        self.provider = make_provider(settings)

    # -- tool dispatch ----------------------------------------------------------
    def _run_tools(self, question: str) -> dict[str, dict]:
        lowered = question.lower()
        results: dict[str, dict] = {}
        zone_ids = _ZONE_ID_RE.findall(question)
        for intent, tool_names in _INTENT_TOOLS.items():
            if intent not in lowered:
                continue
            for name in tool_names:
                if name in results:
                    continue
                if name == "get_zone_forecast":
                    if not zone_ids:
                        continue
                    results[name] = call_tool(name, zone_id=zone_ids[0])
                else:
                    results[name] = call_tool(name)
        return results

    # -- public API ------------------------------------------------------------------
    def ask(self, question: str) -> dict:
        check = screen_input(question)
        if not check.allowed:
            return {
                "allowed": False,
                "answer": f"I can't help with that: {check.reason}",
                "citations": [],
                "tool_calls_used": [],
                "guardrail_flags": check.flags,
            }
        question = check.sanitized
        tool_results = self._run_tools(question)
        evidence = self.index.retrieve(question, top_k=4)

        has_tool_data = any("error" not in r for r in tool_results.values())
        if not has_tool_data and not require_grounding(evidence):
            evidence = []  # nothing worth citing -> abstain path

        composed = self.provider.compose(question, evidence, tool_results)
        return {
            "allowed": True,
            "answer": composed["answer"],
            "citations": composed["citations"],
            "tool_calls_used": composed["tool_calls_used"],
            "provider": self.provider.name,
        }
