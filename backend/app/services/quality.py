"""Post-checks on model output: contradictions, one-line requests, readable labels."""

from __future__ import annotations

import re

from app.schemas.analysis import ClientQuestion, ConfirmedFinding, MissingFinding, UnclearFinding

# Threads and follow-ups report *changes* as contradictions; the latest value stays confirmed.
_THREAD = re.compile(r"^Client reply:|^From:|^\[[^\]\n]*\d[^\]\n]*\]|^\d{1,2}/\d{1,2}/\d{2,4},", re.MULTILINE)
_PLAIN_ASK = re.compile(
    r"\b(?:i|we)?\s*(?:need|want|build|create|make|design)\s+(?:me\s+)?(?:an?\s+)?"
    r"(app|website|logo|video|platform)\b",
    re.IGNORECASE,
)


def demote_conflicts(confirmed: list, unclear: list, contradictions: list, source_text: str):
    """A claim that is part of a contradiction is not yet confirmed."""
    if _THREAD.search(source_text):
        return confirmed, unclear
    statements = [s.lower() for c in contradictions for s in c.statements if s.strip()]
    keep, moved = [], []
    for item in confirmed:
        quote = item.source_quote.lower()
        if any(s in quote or quote in s for s in statements):
            moved.append(
                UnclearFinding(
                    id=f"UC{len(moved) + 1:03d}",
                    title=item.title,
                    description=item.description,
                    reason="This conflicts with another statement in the request.",
                    source_quote=item.source_quote,
                    suggested_question=f"Please confirm: is “{item.source_quote}” still required?",
                    category=item.category,
                    evidence_status=item.evidence_status,
                )
            )
        else:
            keep.append(item)
    return keep, unclear + moved


def add_plain_request(confirmed: list, unclear: list, source_text: str) -> list:
    """"Need an app." states one thing clearly, so do not leave Confirmed empty."""
    if confirmed or unclear or re.search(r"\b(?:maybe|might|not sure|no|don['’]?t)\b", source_text, re.I):
        return confirmed
    match = _PLAIN_ASK.search(source_text)
    if not match:
        return confirmed
    thing = match.group(1).lower()
    return [
        ConfirmedFinding(
            id="C001",
            title=f"{thing.capitalize()} requested",
            description=f"The client asked for this: {thing}.",
            source_quote=match.group(0).strip(),
            category="project_type",
        )
    ]


def readable_dependencies(dependencies: list, findings: list) -> list:
    """Show requirement titles instead of internal IDs or labels that match nothing."""
    by_id = {f.id: f.title for f in findings}
    titles = {f.title.lower(): f.title for f in findings}
    result = []
    for item in dependencies:
        raw = (item.related_requirement or "").strip()
        words = set(raw.lower().split())
        match = by_id.get(raw) or titles.get(raw.lower())
        if not match and words:
            best = max(findings, key=lambda f: len(words & set(f.title.lower().split())), default=None)
            if best and words & set(best.title.lower().split()):
                match = best.title
        # Keep a readable label that matches nothing; only hide bare IDs.
        if not match and raw and not re.fullmatch(r"[A-Z]{1,3}\d+", raw):
            match = raw
        assets = re.compile(r"logo|brand|photo|image", re.IGNORECASE)
        if match and assets.search(str(getattr(item, "name", ""))) and not assets.search(match):
            match = None
        result.append(item.model_copy(update={"related_requirement": match}))
    return result


_DEADLINE = re.compile(
    r"\b(?:deadline is|due (?:on|by)|deliver(?:ed)? by|launch by)\s+"
    r"((?:\d{1,2}\s+[A-Z][a-z]+|[A-Z][a-z]+\s+\d{1,2})(?:,?\s+\d{4})?)",
    re.IGNORECASE,
)


def add_deadline(confirmed: list, unclear: list, source_text: str) -> list:
    """Keep a plainly stated deadline even when the model leaves it out."""
    match = _DEADLINE.search(source_text)
    if not match or _THREAD.search(source_text):
        return confirmed
    date = match.group(1)
    if any(date.lower() in (f.source_quote or "").lower() for f in [*confirmed, *unclear]):
        return confirmed
    return [
        *confirmed,
        ConfirmedFinding(
            id=f"C9{len(confirmed):02d}",
            title="Project deadline",
            description=f"The client gave a deadline of {date}.",
            source_quote=match.group(0),
            category="timeline",
        ),
    ]


def slim_for_brief(analysis: dict) -> dict:
    """Send the brief prompt only what it writes from, to stay inside token limits."""
    skip = {"meta", "summary", "checklist", "client_questions", "vague_phrases", "evidence_status", "id"}

    def clean(value):
        if isinstance(value, dict):
            return {k: clean(v) for k, v in value.items() if k not in skip and v not in (None, "", [])}
        if isinstance(value, list):
            return [clean(v) for v in value]
        return value

    return clean(analysis)


_NUMBERS = re.compile(r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", re.IGNORECASE)
_EXAMPLES = re.compile(r"\s*\((?=[^)]*(?:\be\.g\.|\betc\b|such as|for example))[^)]*\)", re.IGNORECASE)
_EXTRA_MEDIA = re.compile(r"\btext(?:ual)?,? (?:and|&) (?:images|media)\b|\btext, images,? and media\b", re.IGNORECASE)


def widen_quotes(confirmed: list, source_text: str) -> list:
    """If a title states a number, the quote must show it. The quote stays verbatim."""
    result = []
    for item in confirmed:
        start = source_text.find(item.source_quote)
        for number in _NUMBERS.findall(item.title):
            if start < 0 or re.search(rf"\b{number}\b", item.source_quote, re.IGNORECASE):
                continue
            found = re.compile(rf"\b{number}\b", re.IGNORECASE).search(source_text, start)
            if not found:
                continue
            stop = re.compile(r"[.!?](?:\s|$)|\n").search(source_text, found.end())
            end = stop.start() if stop else len(source_text)
            item = item.model_copy(update={"source_quote": source_text[start:end].strip()})
        result.append(item)
    return result


def drop_responsive(value: str) -> str:
    value = re.sub(r"\s+and responsive\b|\bresponsive and\s+", " ", value, flags=re.IGNORECASE)
    value = re.sub(r"(?<![-\w])responsive,?\s+", "", value, flags=re.IGNORECASE)
    return re.sub(r" {2,}", " ", value)


def strip_inventions(items: list, source_text: str) -> list:
    """Remove example lists and media types the client never mentioned."""
    mentions_media = re.search(r"\b(?:images?|photos?|pictures?|media|videos?)\b", source_text, re.I)

    def clean(value: str) -> str:
        value = _EXAMPLES.sub("", value)
        if "responsive" not in source_text.lower():
            value = drop_responsive(value)
        if not mentions_media:
            value = _EXTRA_MEDIA.sub(lambda m: "Content" if m.group(0)[0].isupper() else "content", value)
        return value

    result = []
    for item in items:
        update = {
            name: clean(value)
            for name, value in item.model_dump().items()
            if isinstance(value, str) and name not in {"source_quote", "title"} and clean(value) != value
        }
        name = getattr(item, "name", None)
        if isinstance(name, str):
            update.pop("name", None)
            if _EXAMPLES.search(name):
                update["name"] = _EXAMPLES.sub("", name)
        result.append(item.model_copy(update=update))
    return result


def one_line_unknowns(unclear: list, source_text: str):
    """For "Need an app.", purpose or platform were never mentioned: they are Missing."""
    request = source_text.strip().rstrip(".!").lower()
    if len(request.split()) > 6:
        return unclear, []
    keep, missing = [], []
    for item in unclear:
        quote = (item.source_quote or "").strip().rstrip(".!").lower()
        if quote == request and re.search(r"purpose|platform|feature|audience|scope", item.title, re.I):
            missing.append(
                MissingFinding(
                    id=f"M9{len(missing):02d}",
                    title=item.title,
                    reason="The request does not say this.",
                    suggested_question=item.suggested_question or f"Can you tell me about: {item.title}?",
                    priority="high",
                )
            )
        else:
            keep.append(item)
    return keep, missing


def bad_shape(raw: object) -> bool:
    """A finding list that arrives as plain text means the answer is broken."""
    if not isinstance(raw, dict) or not raw:
        return True
    keys = ("confirmed", "unclear", "missing", "confirmed_requirements", "unclear_requirements")
    return any(isinstance(raw.get(k), (str, int, float)) and raw.get(k) not in ("", None) for k in keys)


_BASICS = (
    ("Budget", r"budget|₹|\$|\brs\b|\binr\b|price|cost", "What budget do you have for this project?"),
    ("Domain and hosting", r"domain|hosting", "Do you already have a domain name and hosting?"),
    ("Design direction", r"design|style|colou?r|theme|brand", "Do you have a design style or colours in mind?"),
)


def basic_gaps(missing: list, questions: list, source_text: str):
    """Add budget, hosting and design questions that nobody has raised yet."""
    # Only top up a thin list: a detailed set of gaps is left as the model wrote it.
    if len(missing) > 2 or not re.search(r"\b(?:website|app|platform)\b", source_text, re.I):
        return missing, questions
    missing, questions = list(missing), list(questions)
    asked = " ".join([f"{m.title} {m.suggested_question}" for m in missing] + [q.question for q in questions])
    for title, topic, question in _BASICS:
        if re.search(topic, source_text, re.I) or re.search(topic, asked, re.I):
            continue
        number = len(missing) + 1
        missing.append(
            MissingFinding(id=f"M9{number:02d}", title=title, reason="The request does not say this.",
                           suggested_question=question, priority="medium")
        )
        questions.append(
            ClientQuestion(id=f"Q9{number:02d}", question=question, reason="Not stated in the request.",
                           priority="medium", related_finding_id=f"M9{number:02d}")
        )
    return missing, questions


def unique_tasks(tasks: list) -> list:
    """Drop a task that names the same topic as an earlier one."""
    filler = {"confirm", "potential", "addition", "feature", "details", "information", "requirement",
              "the", "a", "of", "exact", "inclusion"}
    seen, result = [], []
    for item in tasks:
        topic = set(re.findall(r"[a-z]+", item.task.lower())) - filler
        if item.task.lower().startswith("confirm"):
            topic -= {"for", "and", "website", "blog", "provision"} if "content" in topic else set()
        if topic and topic in seen:
            continue
        seen.append(topic)
        result.append(item)
    return result


def show_deadline(timeline: list[str], confirmed: list) -> list[str]:
    """A confirmed deadline must appear in the brief's timeline."""
    found = next((f for f in confirmed if "deadline" in f.title.lower()), None)
    if not found:
        return timeline
    rest = [line for line in timeline if not re.search(r"deadline.*to be confirmed", line, re.IGNORECASE)]
    if any(found.source_quote.lower() in line.lower() for line in rest):
        return rest
    return [f"Project deadline (confirmed): “{found.source_quote.rstrip('.')}”", *rest]


_DEV_WORK = re.compile(r"^\W*(?:design|develop|build|implement|test|deploy|code)\b", re.IGNORECASE)


def polish_brief(draft, confirmed: list):
    """Remove repeats and keep developer work out of the client's duties."""
    def topic(line: str) -> str:
        return re.sub(r"\W+", " ", line.split(":")[0].split("(")[0]).strip().lower()

    missing = {topic(line) for line in draft.missing_information}
    draft.unresolved_requirements = [x for x in draft.unresolved_requirements if topic(x) not in missing]
    draft.client_responsibilities = [
        r for r in draft.client_responsibilities
        if not any(isinstance(v, str) and len(v.split()) > 2 and _DEV_WORK.match(v) for v in r.model_dump().values())
    ]
    stated = {f.title.lower(): f.source_quote for f in confirmed
              if re.search(r"budget|deadline", f.title, re.IGNORECASE)}
    draft.confirmed_scope = [
        f"{line} (“{stated[topic(line)]}”)" if topic(line) in stated and not re.search(r"\d", line) else line
        for line in draft.confirmed_scope
    ]
    if draft.timeline and draft.timeline[0].startswith("Project deadline (confirmed)"):
        draft.timeline = [draft.timeline[0]] + [x for x in draft.timeline[1:] if "deadline" not in x.lower()]
    return draft
