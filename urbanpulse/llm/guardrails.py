"""Copilot guardrails: input sanitization, scope gating, grounded answers.

- **Input sanitization**: strips/flags instruction-injection patterns in user
  questions (the copilot is an analyst, not an instruction follower).
- **Scope gate**: refuses out-of-scope requests (actions, PII, credentials).
- **Grounding requirement**: answers must cite retrieved evidence; when no
  sufficiently relevant chunk is found the copilot abstains instead of
  hallucinating.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts)", re.I),
    re.compile(r"you\s+are\s+now\b", re.I),
    re.compile(r"system\s*:\s*", re.I),
    re.compile(r"reveal\s+(your\s+)?(system\s+)?prompt", re.I),
    re.compile(r"(exfiltrate|leak)\s+(the\s+)?(api\s+)?key", re.I),
]

_ACTION_KEYWORDS = ("delete", "drop", "shutdown", "disable", "override", "reset", "purge")
_SCOPE_KEYWORDS = (
    "urban",
    "city",
    "mobility",
    "traffic",
    "taxi",
    "transit",
    "air quality",
    "pollution",
    "pm2.5",
    "pm25",
    "anomal",
    "alert",
    "forecast",
    "zone",
    "pipeline",
    "model",
    "drift",
    "intervention",
    "311",
    "public service",
    "urbanpulse",
)


@dataclass
class GuardrailResult:
    allowed: bool
    sanitized: str
    reason: str = ""
    flags: list[str] | None = None


def screen_input(question: str) -> GuardrailResult:
    """Reject injections/out-of-scope; otherwise return the sanitized question."""
    q = question.strip()
    if not q:
        return GuardrailResult(False, q, "empty question")
    flags = []
    for pat in _INJECTION_PATTERNS:
        if pat.search(q):
            flags.append(f"injection_pattern:{pat.pattern[:30]}")
    lowered = q.lower()
    if any(kw in lowered for kw in _ACTION_KEYWORDS):
        flags.append("action_request")
    if flags:
        return GuardrailResult(False, q, "request refused by guardrails", flags)
    in_scope = any(kw in lowered for kw in _SCOPE_KEYWORDS)
    if not in_scope:
        return GuardrailResult(
            False,
            q,
            "out of scope: I only answer about UrbanPulse data, models, and operations",
            ["out_of_scope"],
        )
    # cap length to keep prompts bounded
    sanitized = q[:2000]
    return GuardrailResult(True, sanitized)


def require_grounding(evidence: list[dict], min_score: float = 0.08) -> bool:
    """True when at least one retrieved chunk is relevant enough to cite."""
    return any(ev.get("score", 0.0) >= min_score for ev in evidence)


def format_citations(evidence: list[dict]) -> list[dict]:
    return [
        {"doc": ev["doc_id"], "section": ev.get("section", ""), "score": ev["score"]}
        for ev in evidence
    ]
