"""Find requirements the client later dropped ("remove the blog", "no blog")."""

from __future__ import annotations

import re

from app.services.ordering import oldest_first

_REMOVAL = re.compile(
    r"\b(?:remove|drop|cancel|scrap|skip|no need for|forget about|forget|leave out|don['’]?t (?:need|want)|do not (?:need|want)|no)"
    r"\s+((?:[a-z-]+ ?){1,4})",
    re.IGNORECASE,
)
_FILLER = {"old", "existing", "current", "previous", "extra", "outdated", "unused", "the", "a", "an", "any", "that", "this", "please", "now", "for", "it", "section", "feature", "anymore"}
_NOT_FEATURES = {"budget", "problem", "rush", "idea", "longer", "issue", "worries", "deadline", "one", "need"}


def removed_terms(text: str) -> list[str]:
    """Return features whose last mention in the text is a removal."""
    lower = oldest_first(text or "").lower()
    found: list[str] = []
    for match in _REMOVAL.finditer(lower):
        words = [w for w in match.group(1).split() if w not in _FILLER]
        if not words or words[0] in _NOT_FEATURES:
            continue
        term = words[0]
        if words[:2] == ["contact", "form"] or words[:2] == ["product", "pages"]:
            term = " ".join(words[:2])
        # A later mention means the client brought it back.
        if not re.search(rf"\b{re.escape(term)}\b", lower[match.end():]) and term not in found:
            found.append(term)
    for match in _NOT_NEEDED.finditer(lower):
        term = match.group(1)
        if term not in _NOT_FEATURES | _FILLER and term not in found:
            if not re.search(rf"\b{re.escape(term)}\b", lower[match.end():]):
                found.append(term)
    return found


_NOT_NEEDED = re.compile(r"\b([a-z-]+)\s+(?:is\s+|are\s+)?(?:not needed|not required)\b")


def mentions(value: str, terms: list[str]) -> bool:
    return any(re.search(rf"\b{re.escape(t)}\b", value.lower()) for t in terms)


_MONTH = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
_VALUE_PATTERNS = (
    re.compile(rf"\b(?:\d{{1,2}}(?:st|nd|rd|th)?\s+{_MONTH}|{_MONTH}\s+\d{{1,2}}(?:st|nd|rd|th)?)\b", re.IGNORECASE),
    re.compile(r"(?:₹|\brs\.?|\binr|\$)\s?\d[\d,]*", re.IGNORECASE),
)
_CHANGE_CUE = re.compile(r"\b(?:now|instead|make (?:the|it)|chang\w*|mov\w*|push\w*|extend\w*|postpone\w*|new|actually|revised)\b", re.IGNORECASE)


_HEADERS = re.compile(
    r"^(?:Date|Sent):.*$|^\[[^\]\n]*\]|^\d{1,2}/\d{1,2}/\d{2,4},[^-\n]*-", re.MULTILINE | re.IGNORECASE
)


def superseded_values(text: str) -> dict[str, str]:
    """Map each old date or amount to its replacement, only when the client says it changed."""
    replaced: dict[str, str] = {}
    text = oldest_first(text or "")
    text = _HEADERS.sub("", text or "")  # message timestamps are not requirements
    for pattern in _VALUE_PATTERNS:
        current = None
        for line in re.split(r"\n|(?<=[.!?])\s+", text or ""):
            for match in pattern.finditer(line):
                value = match.group(0)
                if current and value.lower() != current.lower() and _CHANGE_CUE.search(line):
                    replaced = {old: (value if new == current else new) for old, new in replaced.items()}
                    replaced[current] = value
                    current = value
                elif current is None:
                    current = value
    replaced.pop(current if replaced else "", None)
    return replaced


def apply_values(items: list, replaced: dict[str, str], source_text: str = "") -> list:
    """Update outdated values. Quotes are never edited: they move to the newer sentence."""
    result = []
    for item in items:
        update = {}
        for name, value in item.model_dump().items():
            if not isinstance(value, str):
                continue
            new_value = value
            for old, new in replaced.items():
                if old not in new_value:
                    continue
                if name != "source_quote":
                    new_value = new_value.replace(old, new)
                    continue
                newer = [x.strip() for x in re.split(r"\n|(?<=[.!?])\s+", source_text) if new in x]
                if newer:
                    new_value = newer[-1]
            if new_value != value:
                update[name] = new_value
        result.append(item.model_copy(update=update))
    return result


def drop_items(items: list, terms: list[str]) -> list:
    """Drop entries that talk about a removed feature."""
    return [
        item for item in items
        if not mentions(" ".join(v for v in item.model_dump().values() if isinstance(v, str)), terms)
    ]


def scrub(text: str, terms: list[str]) -> str:
    """Take a removed feature out of a summary sentence or title."""
    for term in terms:
        text = re.sub(rf"\s+without\s+(?:an?\s+|the\s+)?{re.escape(term)}\b", "", text, flags=re.IGNORECASE)
        text = re.sub(
            rf"(?:,\s*|\s+(?:and|with|plus)\s+(?:an?\s+|the\s+)?){re.escape(term)}\b(?:\s+(?:feature|section))?",
            "", text, flags=re.IGNORECASE,
        )
    return text


_THREAD_START = re.compile(r"^From:|^\[[^\]\n]*\d[^\]\n]*\]|^\d{1,2}/\d{1,2}/\d{2,4},", re.MULTILINE)
_SENTENCES = re.compile(r"(?<=[.!?])\s+")


def drop_sentences(text: str, terms: list[str]) -> str:
    kept = [s for s in _SENTENCES.split(text) if not mentions(s, terms)]
    return " ".join(kept) if kept else text


def trim_quotes(findings: list, terms: list[str]) -> list:
    """Shorten a quote to its sentences about other things. It stays word for word."""
    result = []
    for item in findings:
        quote = item.source_quote
        parts = [s for s in _SENTENCES.split(quote) if not mentions(s, terms)]
        shorter = " ".join(parts)
        if parts and shorter != quote and shorter in quote:
            item = item.model_copy(update={"source_quote": shorter})
        result.append(item)
    return result


def late_changes(text: str) -> list[tuple[str, str]]:
    """Dates and amounts the client changed inside a chat or email thread."""
    if not _THREAD_START.search(text) or "Client reply:" in text:
        return []
    return list(superseded_values(text).items())


def strip_exclusions(text: str, terms: list[str]) -> str:
    """Take out asides such as "(no blog)" or "without a blog"."""
    for term in terms:
        t = re.escape(term)
        text = re.sub(rf"\s*\((?:no|without)\s+(?:an?\s+|the\s+)?{t}[^)]*\)", "", text, flags=re.IGNORECASE)
        text = re.sub(rf"\s+without\s+(?:an?\s+|the\s+)?{t}\b", "", text, flags=re.IGNORECASE)
    return text


def clean_exclusions(items: list, terms: list[str]) -> list:
    result = []
    for item in items:
        update = {
            name: strip_exclusions(value, terms)
            for name, value in item.model_dump().items()
            if isinstance(value, str) and name != "source_quote"
        }
        result.append(item.model_copy(update=update))
    return result
