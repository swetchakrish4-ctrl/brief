"""Rule-based potential contradiction detection (pricing conflicts)."""

from __future__ import annotations

import re
from typing import Optional

from app.schemas.analysis import ContradictionFinding

_FREE_RE = re.compile(
    r"\b(?:completely\s+|totally\s+|entirely\s+|100%\s*)?free(?:\s+(?:subscription|platform|service|website|site|app|access|plan|version|tool)){0,3}\b",
    re.IGNORECASE,
)
# Ordered from most specific (amount + payer) to least specific.
_PAID_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:users?|customers?|members?|subscribers?|people|clients?)\s+(?:will\s+|would\s+|have to\s+)?"
        r"(?:pay|pays|paying|paid)\b[^.,;!?\n]{0,40}",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:pay|pays|paying|paid)\b[^.,;!?\n]{0,30}", re.IGNORECASE),
    re.compile(
        r"(?:₹|rs\.?|inr|\$|usd|€|£)\s*\d[\d,]*(?:\.\d+)?(?:\s*(?:per|a|every|/)\s*(?:month|year|week|day))?",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:paid|payment|payment functionality|subscription fee|monthly fee|fees?|charges?|price|pricing)\b",
        re.IGNORECASE,
    ),
)

PAID_KEYWORDS_RE = re.compile(
    r"\b(?:pay|pays|paid|paying|payment|payments|subscription fee|monthly fee|fee|fees|charge|charges|price|pricing|₹|rs\.?|inr|\$|usd|€|£)\b",
    re.IGNORECASE,
)


def _first_paid_phrase(source: str) -> Optional[str]:
    for pattern in _PAID_PATTERNS:
        match = pattern.search(source)
        if match and match.group(0).strip():
            return match.group(0).strip()
    return None


def detect_pricing_contradiction(source_text: str) -> Optional[ContradictionFinding]:
    """Detect a free-vs-paid pricing conflict using concrete signals in the text."""
    source = source_text or ""
    free_match = _FREE_RE.search(source)
    if not free_match:
        return None
    paid_phrase = _first_paid_phrase(source)
    if not paid_phrase:
        return None

    free_phrase = free_match.group(0).strip()
    statements = sorted(
        {(free_phrase, free_match.start()), (paid_phrase, source.find(paid_phrase))},
        key=lambda item: item[1],
    )
    statement_texts = [text for text, _ in statements if text]

    return ContradictionFinding(
        title="Potential contradiction: free vs paid pricing",
        statements=statement_texts,
        explanation=(
            f'The client describes the project as free ("{free_phrase}") while also mentioning '
            f'paid or payment-related terms ("{paid_phrase}"). The intended pricing model is unclear.'
        ),
        impact=(
            "The pricing model changes the business logic, payment integration and scope. "
            "Confirm the model before any payment work begins."
        ),
        suggested_question=(
            "Should the platform offer free access, paid subscriptions, or a combination of both?"
        ),
        priority="high",
    )


def ai_mentions_pricing_conflict(finding: ContradictionFinding) -> bool:
    """Return True when an AI contradiction finding already covers free-vs-paid."""
    text = " ".join(
        [
            finding.title,
            finding.explanation,
            finding.impact,
            finding.suggested_question,
            *finding.statements,
        ]
    ).lower()
    has_free = "free" in text
    has_paid = bool(PAID_KEYWORDS_RE.search(text))
    return has_free and has_paid
