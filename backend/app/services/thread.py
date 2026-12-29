"""When the user says who the client is, other people's ideas are not requirements."""

from __future__ import annotations

import re

from app.schemas.analysis import AnalysisResponse, UnclearFinding
from app.services.ordering import oldest_first

_LINE = re.compile(
    r"^(?:\[[^\]]*\]\s*|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4},[^-\n]*-\s*)([^:\n]{1,40}):\s*(.*)$"
)
_FROM = re.compile(r"^From:\s*(.+)$", re.IGNORECASE)
_REPLY = re.compile(r"^Client reply:\s*(.*)$")
_AGREES = re.compile(r"^\W*(?:yes|yeah|yep|ok|okay|sure|agreed|sounds good|go ahead|please do)\b", re.IGNORECASE)


def messages(source: str, client: str) -> list[tuple[str, str]]:
    found: list[list[str]] = []
    for line in source.splitlines():
        if m := _LINE.match(line):
            found.append([m.group(1).strip(), m.group(2)])
        elif m := _FROM.match(line):
            found.append([m.group(1).strip(), ""])
        elif m := _REPLY.match(line):
            found.append([client, m.group(1)])
        elif found and not re.match(r"^(?:Date|Sent|To|Cc|Subject):", line, re.IGNORECASE):
            found[-1][1] += "\n" + line
    return [(sender, text) for sender, text in found]


def only_client(data: AnalysisResponse, source: str, client: str) -> AnalysisResponse:
    """Move a claim to Unclear when only someone else said it and the client never agreed."""
    thread = messages(oldest_first(source), client)
    if not client or not any(sender == client for sender, _ in thread):
        return data
    keep, moved = [], []
    for item in data.confirmed:
        said = item.source_quote.strip().splitlines()[-1]
        prefix = _LINE.match(said)
        quote = " ".join((prefix.group(2) if prefix else said).lower().split())
        hits = [i for i, (_, text) in enumerate(thread) if quote in " ".join(text.lower().split())]
        if not hits or any(thread[i][0] == client for i in hits):
            keep.append(item)
            continue
        answer = next((text for sender, text in thread[hits[0] + 1:] if sender == client), "")
        if _AGREES.match(answer.strip()):
            keep.append(item)
            continue
        moved.append(
            UnclearFinding(
                id=f"US{len(moved) + 1:03d}",
                title=item.title,
                description=item.description,
                reason=f"Suggested by {thread[hits[0]][0]}; the client has not agreed.",
                source_quote=item.source_quote,
                suggested_question=f"Would you like this included: {item.title}?",
                category=item.category,
                evidence_status=item.evidence_status,
            )
        )
    if not moved:
        return data
    dropped = {m.title.lower() for m in moved}
    data.confirmed = keep
    data.unclear = [*data.unclear, *moved]
    data.checklist = [c for c in data.checklist if not any(t in c.task.lower() for t in dropped)]
    data.deliverables = [d for d in data.deliverables if d.title.lower() not in dropped]
    data.summary.total_confirmed = len(data.confirmed)
    data.summary.total_unclear = len(data.unclear)
    data.summary.total_checklist_items = len(data.checklist)
    data.summary.needs_clarification = True
    return data
