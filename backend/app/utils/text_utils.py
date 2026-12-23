"""Text helpers for evidence verification and quote handling."""

from __future__ import annotations

import re
import unicodedata

_WHITESPACE_RE = re.compile(r"\s+")
_ELLIPSIS_RE = re.compile(r"\s*(?:\.\.\.|…)\s*")


def normalize_whitespace(text: str) -> str:
    return _WHITESPACE_RE.sub(" ", text).strip()


def normalize_for_match(text: str) -> str:
    """Normalize text for case-insensitive, whitespace-insensitive comparison."""
    normalized = unicodedata.normalize("NFKC", text or "")
    normalized = normalized.replace("\u2019", "'").replace("\u2018", "'")
    normalized = normalized.replace("\u201c", '"').replace("\u201d", '"')
    return normalize_whitespace(normalized).casefold()


def quote_fragments(quote: str) -> list[str]:
    """Split a quote on ellipses so 'a ... b' can be checked as two fragments."""
    parts = [normalize_for_match(part) for part in _ELLIPSIS_RE.split(quote or "")]
    return [part for part in parts if part]


def is_quote_supported(quote: str | None, source: str) -> bool:
    """Return True only when the quote appears in the source text.

    Matching ignores case, whitespace differences and curly quote variants.
    Ellipsis-separated fragments must all exist in the source.
    """
    fragments = quote_fragments(quote or "")
    if not fragments:
        return False
    source_normalized = normalize_for_match(source)
    return all(fragment in source_normalized for fragment in fragments)


def sentence_around(text: str, start: int, end: int | None = None) -> str:
    """Return the sentence (or line) that contains the given span."""
    if end is None:
        end = start
    boundaries = ".!?\n"
    left = start
    while left > 0 and text[left - 1] not in boundaries:
        left -= 1
    right = max(end, start)
    while right < len(text) and text[right] not in boundaries:
        right += 1
    if right < len(text) and text[right] in ".!?":
        right += 1
    snippet = text[left:right].strip()
    return snippet or text.strip()


def clip(text: str, limit: int = 160) -> str:
    """Shorten text for compact labels, keeping it on one line."""
    cleaned = normalize_whitespace(text)
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip() + "…"
