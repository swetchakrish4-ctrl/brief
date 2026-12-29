"""Email threads are often pasted newest first. Read them oldest first."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

_BLOCK = re.compile(r"(?m)^(?=From:)")
_DATE = re.compile(r"(?mi)^(?:Date|Sent):\s*(.+)$")
_FORMATS = ("%d %b %Y %H:%M", "%b %d %Y %H:%M", "%d %B %Y %H:%M", "%B %d %Y %H:%M",
            "%d %b %Y %I:%M %p", "%b %d %Y %I:%M %p", "%d/%m/%Y %H:%M", "%d %b %Y", "%b %d %Y")


def _when(block: str):
    found = _DATE.search(block)
    if not found:
        return None
    text = re.sub(r"^(?:mon|tue|wed|thu|fri|sat|sun)\w*,?\s+", "", found.group(1).strip(), flags=re.I)
    text = re.sub(r"\s+(?:at\s+)?", " ", text.replace(",", " ")).replace(" at ", " ").strip()
    text = re.sub(r"\s*(?:[+-]\d{4}|IST|GMT|UTC)$", "", text)
    # Standard email dates ("Mon, 21 Dec 2026 11:15:00 +0530").
    try:
        parsed = parsedate_to_datetime(found.group(1).strip())
        if parsed.tzinfo:
            parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
        return parsed
    except (TypeError, ValueError):
        pass
    text = re.sub(r"(\d{1,2}:\d{2}):\d{2}", r"\1", text)
    for fmt in _FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def oldest_first(source: str) -> str:
    """Reorder email blocks by date. Anything unclear is left exactly as pasted."""
    mail, marker, replies = (source or "").partition("\n\nClient reply:")
    if marker:
        return oldest_first(mail) + marker + replies
    parts = [p for p in _BLOCK.split(source or "") if p.strip()]
    if len(parts) < 2 or not all(p.startswith("From:") for p in parts):
        return source
    times = [_when(p) for p in parts]
    if any(t is None for t in times):
        return source
    return "\n\n".join(p.strip() for _, p in sorted(zip(times, parts), key=lambda pair: pair[0]))
