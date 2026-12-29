"""Evidence verification for AI-generated findings.

Rules:
- Confirmed findings must have a quote that exists in the original request.
  If the quote cannot be verified, the finding is downgraded to unclear.
- Unclear findings keep a quote only when it exists in the original request.
- Missing findings never carry a quote.
- Explicitly stated responsibilities and dependencies require a verified quote,
  otherwise they are downgraded to "suggested".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.analysis import (
    AnalysisData,
    ConfirmedFinding,
    DependencyItem,
    MissingFinding,
    ResponsibilityItem,
    TimelineItem,
    UnclearFinding,
)
from app.utils.text_utils import is_quote_supported, normalize_whitespace, quote_fragments


@dataclass
class EvidenceResult:
    confirmed: list[ConfirmedFinding] = field(default_factory=list)
    unclear: list[UnclearFinding] = field(default_factory=list)
    missing: list[MissingFinding] = field(default_factory=list)
    timeline: list[TimelineItem] = field(default_factory=list)
    responsibilities: list[ResponsibilityItem] = field(default_factory=list)
    dependencies: list[DependencyItem] = field(default_factory=list)
    verified: int = 0
    rejected: int = 0
    warnings: list[str] = field(default_factory=list)


def _fallback_question(title: str) -> str:
    cleaned = normalize_whitespace(title) or "this requirement"
    return f"Could you confirm the requirement: {cleaned}?"


def _expand_ellipsis(quote: str, source_text: str) -> str:
    """Replace an ellipsis quote like 'a ... b' with the exact verbatim span from source_text."""
    if "..." not in quote and "…" not in quote:
        return quote
    frags = quote_fragments(quote)
    if not frags:
        return quote
    lower = source_text.casefold()
    start = lower.find(frags[0])
    if start < 0:
        return quote
    end = lower.find(frags[-1], start)
    if end < 0:
        return quote
    return source_text[start : end + len(frags[-1])].strip()


def validate_evidence(draft: AnalysisData, source_text: str) -> EvidenceResult:
    result = EvidenceResult()
    downgraded_confirmed = 0
    removed_unclear_quotes = 0
    downgraded_responsibilities = 0
    downgraded_dependencies = 0

    # --- Confirmed findings -------------------------------------------------
    for finding in draft.confirmed:
        title = normalize_whitespace(finding.title)
        if not title:
            continue
        description = normalize_whitespace(finding.description) or title
        quote = finding.source_quote.strip()
        if is_quote_supported(quote, source_text):
            result.verified += 1
            quote = _expand_ellipsis(quote, source_text)
            result.confirmed.append(
                finding.model_copy(
                    update={
                        "title": title,
                        "description": description,
                        "source_quote": quote,
                        "category": (finding.category or "general").strip() or "general",
                        "evidence_status": "verified",
                        "id": "",
                    }
                )
            )
        else:
            if quote:
                result.rejected += 1
            downgraded_confirmed += 1
            result.unclear.append(
                UnclearFinding(
                    title=title,
                    description=description,
                    reason=(
                        "The evidence quote for this requirement was not found in the original "
                        "request, so the requirement cannot be treated as confirmed."
                    ),
                    source_quote=None,
                    suggested_question=_fallback_question(title),
                    category=(finding.category or "general").strip() or "general",
                    evidence_status="unverified",
                )
            )

    # --- Unclear findings ---------------------------------------------------
    for finding in draft.unclear:
        title = normalize_whitespace(finding.title)
        if not title:
            continue
        quote = (finding.source_quote or "").strip()
        if quote and is_quote_supported(quote, source_text):
            result.verified += 1
            quote_value: str | None = quote
            status_value = "verified"
        else:
            if quote:
                result.rejected += 1
                removed_unclear_quotes += 1
            quote_value = None
            status_value = "unverified"
        suggested = normalize_whitespace(finding.suggested_question) or _fallback_question(title)
        result.unclear.append(
            finding.model_copy(
                update={
                    "title": title,
                    "description": normalize_whitespace(finding.description) or title,
                    "reason": normalize_whitespace(finding.reason)
                    or "The client mentioned this item without enough detail to make it actionable.",
                    "source_quote": quote_value,
                    "suggested_question": suggested,
                    "category": (finding.category or "general").strip() or "general",
                    "evidence_status": status_value,
                    "id": "",
                }
            )
        )

    # --- Missing findings ---------------------------------------------------
    for finding in draft.missing:
        title = normalize_whitespace(finding.title)
        if not title:
            continue
        result.missing.append(
            finding.model_copy(
                update={
                    "title": title,
                    "reason": normalize_whitespace(finding.reason)
                    or "This detail was not provided in the client's request.",
                    "impact": normalize_whitespace(finding.impact),
                    "suggested_question": normalize_whitespace(finding.suggested_question)
                    or f"Could you clarify {title.lower()}?",
                    "category": (finding.category or "general").strip() or "general",
                    "source_quote": None,
                    "evidence_status": "not_applicable",
                    "id": "",
                }
            )
        )

    # --- Timeline -----------------------------------------------------------
    downgraded_timeline = 0
    for item in draft.timeline:
        label = normalize_whitespace(item.item)
        if not label:
            continue
        quote = (item.source_quote or "").strip()
        quote_ok = False
        if quote:
            if is_quote_supported(quote, source_text):
                result.verified += 1
                kept_quote: str | None = quote
                quote_ok = True
            else:
                result.rejected += 1
                kept_quote = None
        else:
            kept_quote = None
        date_text = normalize_whitespace(item.date or "") or None
        status_value = item.status
        if status_value == "confirmed":
            # An explicit date must be supported by a verified quote.
            if not quote_ok or not date_text:
                status_value = "to_be_confirmed"
                if not quote_ok:
                    date_text = None
                downgraded_timeline += 1
        result.timeline.append(
            item.model_copy(
                update={
                    "item": label,
                    "date": date_text,
                    "source_quote": kept_quote,
                    "status": status_value,
                    "id": "",
                }
            )
        )

    # --- Responsibilities ---------------------------------------------------
    for item in draft.responsibilities:
        text = normalize_whitespace(item.responsibility)
        if not text:
            continue
        quote = (item.source_quote or "").strip()
        status_value = item.status
        if status_value == "confirmed":
            if quote and is_quote_supported(quote, source_text):
                result.verified += 1
                kept_quote = quote
            else:
                if quote:
                    result.rejected += 1
                status_value = "suggested"
                kept_quote = None
                downgraded_responsibilities += 1
        else:
            if quote and is_quote_supported(quote, source_text):
                kept_quote = quote
            else:
                if quote:
                    result.rejected += 1
                kept_quote = None
        result.responsibilities.append(
            item.model_copy(
                update={
                    "responsibility": text,
                    "status": status_value,
                    "source_quote": kept_quote,
                    "id": "",
                }
            )
        )

    # --- Dependencies -------------------------------------------------------
    for item in draft.dependencies:
        name = normalize_whitespace(item.name)
        if not name:
            continue
        quote = (item.source_quote or "").strip()
        status_value = item.status
        if status_value == "explicitly_stated":
            if quote and is_quote_supported(quote, source_text):
                result.verified += 1
                kept_quote = quote
            else:
                if quote:
                    result.rejected += 1
                status_value = "suggested"
                kept_quote = None
                downgraded_dependencies += 1
        else:
            if quote and is_quote_supported(quote, source_text):
                kept_quote = quote
            else:
                if quote:
                    result.rejected += 1
                kept_quote = None
        result.dependencies.append(
            item.model_copy(
                update={
                    "name": name,
                    "why_needed": normalize_whitespace(item.why_needed)
                    or "This prerequisite is needed to complete the related work.",
                    "related_requirement": normalize_whitespace(item.related_requirement or "")
                    or None,
                    "suggested_owner": normalize_whitespace(item.suggested_owner or "") or None,
                    "status": status_value,
                    "source_quote": kept_quote,
                    "id": "",
                }
            )
        )

    if downgraded_confirmed:
        noun = "requirement was" if downgraded_confirmed == 1 else "requirements were"
        result.warnings.append(
            f"{downgraded_confirmed} confirmed {noun} moved to unclear because the evidence "
            "quote was not found in the original request."
        )
    if removed_unclear_quotes:
        noun = "quote was" if removed_unclear_quotes == 1 else "quotes were"
        result.warnings.append(
            f"{removed_unclear_quotes} unclear finding {noun} removed because the quote "
            "was not found in the original request."
        )
    if downgraded_responsibilities:
        result.warnings.append(
            "A confirmed client responsibility was changed to suggested because no "
            "supporting statement was found in the original request."
        )
    if downgraded_dependencies:
        result.warnings.append(
            "An explicitly stated dependency was changed to suggested because no "
            "supporting statement was found in the original request."
        )
    if downgraded_timeline:
        noun = "date was" if downgraded_timeline == 1 else "dates were"
        result.warnings.append(
            f"{downgraded_timeline} confirmed timeline {noun} moved to 'to be confirmed' "
            "because an exact date could not be verified in the original request."
        )

    return result
