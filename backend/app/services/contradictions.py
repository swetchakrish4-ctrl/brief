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
    source = re.sub(r"\bfree[- ]trial\b", "trial", source_text or "", flags=re.IGNORECASE)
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


_ONE_PAGE_RE = re.compile(r"\b(?:single|one|1)[ -]page\b", re.IGNORECASE)
_MANY_PAGES_RE = re.compile(
    r"\b(?:two|three|four|five|six|seven|eight|nine|ten|[2-9]|\d{2,})\s+(?:\w+\s+)?pages\b",
    re.IGNORECASE,
)


def detect_page_contradiction(source_text: str) -> Optional[ContradictionFinding]:
    """Detect a single-page request that also asks for several pages."""
    one = _ONE_PAGE_RE.search(source_text or "")
    many = _MANY_PAGES_RE.search(source_text or "")
    if not (one and many):
        return None
    return ContradictionFinding(
        title="Potential contradiction: single page vs several pages",
        statements=[one.group(0), many.group(0)],
        explanation="The request mentions both a single page and several pages.",
        impact="The page count changes the scope and the estimate.",
        suggested_question="Should this be one page or several separate pages?",
        priority="high",
    )


_CHEAP_RE = re.compile(r"\b(?:very cheap|cheap|low[- ]budget|low[- ]cost|affordable)\b", re.IGNORECASE)
_BIG_RE = re.compile(r"\b(?:mobile app|payments?|live chat|booking system|marketplace)\b", re.IGNORECASE)


def detect_budget_scope_contradiction(source_text: str) -> Optional[ContradictionFinding]:
    """A very low budget alongside several costly features may not fit."""
    cheap = _CHEAP_RE.search(source_text or "")
    big = list(dict.fromkeys(m.group(0).lower() for m in _BIG_RE.finditer(source_text or "")))
    if not cheap or len(big) < 2:
        return None
    return ContradictionFinding(
        title="Potential contradiction: low budget vs large scope",
        statements=[cheap.group(0), *big],
        explanation="The request asks for low cost and also for several features that take significant work.",
        impact="The full scope may not fit the budget.",
        suggested_question="What is your maximum budget, and which features matter most if not all fit?",
        priority="high",
    )
