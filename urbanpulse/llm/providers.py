"""Copilot answer providers: offline rule-based (default) and LLM-backed.

Both providers receive the same input (question, retrieved evidence, tool
results) and must return a dict with ``answer``, ``citations``, and
``tool_calls_used``. The rule-based provider composes grounded summaries
locally (zero network); the OpenAI-compatible provider is used only when
``COPILOT_PROVIDER`` is ``llm`` (or its alias ``openai``) and an API key is
configured.
"""

from __future__ import annotations

import logging

import httpx

from urbanpulse.settings import Settings
from urbanpulse.settings import settings as default_settings

log = logging.getLogger("urbanpulse.llm.providers")

ABSTENTION = (
    "I could not find sufficiently relevant platform documentation or data to "
    "answer this reliably. Try rephrasing, or ask about zones, forecasts, "
    "alerts, model metrics, pipeline status, or drift."
)


class RuleBasedProvider:
    """Deterministic grounded composer: extractive summary + citations."""

    name = "rule"

    def compose(self, question: str, evidence: list[dict], tool_results: dict) -> dict:
        if not evidence and not tool_results:
            return {"answer": ABSTENTION, "citations": [], "tool_calls_used": []}

        parts: list[str] = []
        if tool_results:
            parts.append("Here is what the platform data shows:")
            for tool_name, result in tool_results.items():
                if "error" in result:
                    continue
                parts.append(f"- **{tool_name}**: {_summarize_result(result)}")
        if evidence:
            parts.append("Grounding from the knowledge base:")
            for ev in evidence[:3]:
                snippet = ev["text"].strip().splitlines()
                lead = snippet[0][:280] if snippet else ev["title"]
                parts.append(f"- [{ev['doc_id']} § {ev.get('section', '?')}] {lead}")
        answer = "\n".join(parts)
        citations = [
            {"doc": ev["doc_id"], "section": ev.get("section", ""), "score": round(ev["score"], 3)}
            for ev in evidence
        ]
        return {
            "answer": answer,
            "citations": citations,
            "tool_calls_used": list(tool_results.keys()),
        }


def _summarize_result(result: dict) -> str:
    if "count" in result and ("zones" in result or "alerts" in result):
        items = result.get("zones") or result.get("alerts") or []
        return f"{result['count']} item(s)" + ("; first: " + str(items[0])[:180] if items else "")
    keys = list(result.keys())[:6]
    return (
        ", ".join(f"{k}={result[k]}" for k in keys if not isinstance(result[k], (dict, list)))
        or f"details for {keys}"
    )


class LLMProvider:
    """OpenAI-compatible chat completions with tools in the prompt."""

    name = "llm"

    def __init__(self, settings: Settings = default_settings):
        self.api_key = settings.openai_api_key
        self.base_url = (settings.openai_base_url or "https://api.openai.com/v1").rstrip("/")
        self.model = settings.copilot_model or "gpt-4o-mini"

    def _system_prompt(self, evidence: list[dict], tool_results: dict) -> str:
        lines = [
            "You are the UrbanPulse AI copilot, a grounded urban-analytics analyst.",
            "Answer ONLY from the provided evidence and tool results below.",
            "If the evidence is insufficient, say so and abstain.",
            "Cite sources as [doc § section]. Never invent numbers.",
            "",
            "EVIDENCE:",
        ]
        for ev in evidence:
            lines.append(f"[{ev['doc_id']} § {ev.get('section', '?')}] {ev['text'][:600]}")
        if tool_results:
            lines.append("\nTOOL RESULTS:")
            for name, res in tool_results.items():
                lines.append(f"{name}: {str(res)[:800]}")
        return "\n".join(lines)

    def compose(self, question: str, evidence: list[dict], tool_results: dict) -> dict:
        if not evidence and not tool_results:
            return {"answer": ABSTENTION, "citations": [], "tool_calls_used": []}
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": self._system_prompt(evidence, tool_results)},
                {"role": "user", "content": question},
            ],
        }
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions", json=payload, headers=headers, timeout=60.0
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
        except Exception as exc:
            log.warning("LLM provider failed (%s); falling back to abstention", exc)
            return {"answer": ABSTENTION, "citations": [], "tool_calls_used": []}
        citations = [
            {"doc": ev["doc_id"], "section": ev.get("section", ""), "score": round(ev["score"], 3)}
            for ev in evidence
        ]
        return {
            "answer": text,
            "citations": citations,
            "tool_calls_used": list(tool_results.keys()),
        }


def make_provider(settings: Settings = default_settings):
    # "openai" is accepted as an alias for "llm": README/.env.example
    # document the value `openai`, so both spellings must route to the same
    # provider rather than silently falling back to rule-based.
    wants_llm = settings.copilot_provider in ("llm", "openai")
    if wants_llm and settings.openai_api_key:
        return LLMProvider(settings)
    if wants_llm:
        log.warning(
            "COPILOT_PROVIDER=%s but no OPENAI_API_KEY; using rule provider",
            settings.copilot_provider,
        )
    return RuleBasedProvider()
