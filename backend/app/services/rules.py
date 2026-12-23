"""Shared deterministic extraction rules (dates, urgency, pricing signals)."""

from __future__ import annotations

import re
from typing import Optional

ASAP_PATTERN = re.compile(r"\b(?:asap|a\.s\.a\.p\.?|as soon as possible)\b", re.IGNORECASE)

_MONTH = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
)
DATE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(rf"\b{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?\b", re.IGNORECASE),
    re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{_MONTH}(?:,?\s+\d{{4}})?\b", re.IGNORECASE),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
)
DEADLINE_KEYWORD_RE = re.compile(
    r"\b(?:deadline|launch(?:ing|es)?|go[- ]live|deliver(?:y|ed)?|due|finish(?:ed)?|complete(?:d)?|"
    r"release(?:d)?|ready|must be (?:live|done|ready)|by)\b",
    re.IGNORECASE,
)


def split_sentences(text: str) -> list[str]:
    """Split text into sentence-like chunks while preserving original wording."""
    chunks = re.split(r"(?<=[.!?])\s+|\n+", text or "")
    return [chunk.strip() for chunk in chunks if chunk and chunk.strip()]


def find_explicit_date(sentence: str) -> Optional[str]:
    for pattern in DATE_PATTERNS:
        match = pattern.search(sentence)
        if match:
            return match.group(0).strip()
    return None


def extract_explicit_deadline(source_text: str) -> Optional[tuple[str, str]]:
    """Return (sentence, date_text) when the request states an explicit deadline."""
    for sentence in split_sentences(source_text):
        if not DEADLINE_KEYWORD_RE.search(sentence):
            continue
        date_text = find_explicit_date(sentence)
        if date_text:
            return sentence, date_text
    return None


def find_asap_quote(source_text: str) -> Optional[str]:
    match = ASAP_PATTERN.search(source_text or "")
    return match.group(0).strip() if match else None


def has_asap(source_text: str) -> bool:
    return bool(ASAP_PATTERN.search(source_text or ""))
