"""Deterministic derivation helpers shared by AI post-processing and the fallback engine.

These functions create IDs, derive deliverables, >acceptance criteria, checklist tasks,
questions and brief sections from validated analysis findings.
"""

from __future__ import annotations

import re
from typing import Iterable, Optional

from app.schemas.analysis import (
    AcceptanceCriterion,
    AnalysisData,
    ChecklistItem,
    ClientQuestion,
    ConfirmedFinding,
    ContradictionFinding,
    DeliverableItem,
    DependencyItem,
    MissingFinding,
    ResponsibilityItem,
    UnclearFinding,
)
from app.schemas.brief import (
    BriefDeliverable,
    BriefDraft,
    BriefResponsibility,
)
from app.utils.text_utils import clip, normalize_whitespace

PRIORITY_ORDER: dict[str, int] = {"high": 0, "medium": 1, "low": 2}


def normalize_priority(value: Optional[str], default: str = "medium") -> str:
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"high", "critical", "urgent"}:
            return "high"
        if lowered in {"low", "minor"}:
            return "low"
        if lowered in {"medium", "normal", "moderate"}:
            return "medium"
    return default


def normalize_status(value: Optional[str], default: str = "not_started") -> str:
    if isinstance(value, str):
        lowered = value.strip().lower().replace("-", "_").replace(" ", "_")
        if lowered in {"completed", "complete", "done"}:
            return "completed"
        if lowered in {"in_progress", "started", "doing"}:
            return "in_progress"
        if lowered in {"not_started", "todo", "pending", "open"}:
            return "not_started"
    return default


def normalize_checklist_source(value: Optional[str], default: str = "to_be_confirmed") -> str:
    if isinstance(value, str):
        lowered = value.strip().lower().replace("-", "_").replace(" ", "_")
        if lowered in {"confirmed", "explicit", "stated"}:
            return "confirmed"
        if lowered in {"suggested", "assumption", "recommended"}:
            return "suggested"
        if lowered in {"to_be_confirmed", "unclear", "missing", "optional", "unconfirmed", "tbc"}:
            return "to_be_confirmed"
    return default


def assign_ids(items: Iterable, prefix: str) -> list:
    """Assign sequential IDs like C001, U001 to a list of models."""
    result = []
    for index, item in enumerate(items, start=1):
        result.append(item.model_copy(update={"id": f"{prefix}{index:03d}"}))
    return result


def _dedupe_keep_order(values: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        cleaned = normalize_whitespace(value)
        key = cleaned.casefold()
        if cleaned and key not in seen:
            seen.add(key)
            result.append(cleaned)
    return result


# ---------------------------------------------------------------------------
# Deliverables
# ---------------------------------------------------------------------------


def derive_deliverables(analysis: AnalysisData) -> list[DeliverableItem]:
    payment_missing = any("payment" in m.title.lower() for m in analysis.missing)
    deliverables: list[DeliverableItem] = []

    def add(title: str, description: str, classification: str, related_id: Optional[str]) -> None:
        cleaned_title = normalize_whitespace(title)
        if not cleaned_title:
            return
        if any(d.title.casefold() == cleaned_title.casefold() for d in deliverables):
            return
        deliverables.append(
            DeliverableItem(
                title=cleaned_title,
                description=normalize_whitespace(description),
                classification="confirmed" if classification == "confirmed" else "to_be_confirmed",
                related_finding_id=related_id,
            )
        )

    for finding in analysis.confirmed:
        title = normalize_whitespace(finding.title)
        lowered = title.lower()
        category = (finding.category or "general").lower()
        if category in {"timeline", "responsibility"}:
            continue
        if category in {"technical"} or lowered.startswith("technology:"):
            tech = title.split(":", 1)[1].strip() if ":" in title else title
            add(
                f"Implementation using {tech}",
                f"The client explicitly requested {tech}.",
                "confirmed",
                finding.id,
            )
            continue
        if "payment provider" in lowered or lowered.startswith("payment method"):
            continue
        if "payment" in lowered:
            if payment_missing:
                add(
                    "Payment integration",
                    "To be confirmed. Payment functionality was requested, but the payment "
                    "provider and payment methods are not defined.",
                    "to_be_confirmed",
                    finding.id,
                )
            else:
                add(
                    "Payment integration",
                    finding.description or "Payment functionality requested by the client.",
                    "confirmed",
                    finding.id,
                )
            continue
        if lowered.startswith("blog"):
            add("Blog", finding.description or "Blog requested by the client.", "confirmed", finding.id)
            continue
        if "mobile" in lowered or "responsive" in lowered:
            add(
                "Mobile-responsive layout",
                finding.description or "The client asked for the site to work well on mobile devices.",
                "confirmed",
                finding.id,
            )
            continue
        if lowered == "website requested":
            title = "Website"
        elif lowered == "app requested":
            title = "App"
        add(
            title,
            finding.description or f"Deliverable derived from the confirmed requirement: {title}.",
            "confirmed",
            finding.id,
        )

    for finding in analysis.unclear:
        title = normalize_whitespace(finding.title)
        lowered = title.lower()
        if "blog" in lowered:
            add(
                "Blog",
                "To be confirmed. The client mentioned a blog as an optional addition.",
                "to_be_confirmed",
                finding.id,
            )
        else:
            description = normalize_whitespace(finding.reason)
            add(
                title,
                f"To be confirmed. {description}" if description else "To be confirmed.",
                "to_be_confirmed",
                finding.id,
            )

    return deliverables


# ---------------------------------------------------------------------------
# Acceptance criteria
# ---------------------------------------------------------------------------


def derive_acceptance_criteria(analysis: AnalysisData) -> list[AcceptanceCriterion]:
    criteria: list[str] = []

    def add(text: str) -> None:
        cleaned = normalize_whitespace(text)
        if cleaned and cleaned.casefold() not in {c.casefold() for c in criteria}:
            criteria.append(cleaned)

    for finding in analysis.confirmed:
        title = normalize_whitespace(finding.title)
        lowered = title.lower()
        category = (finding.category or "general").lower()
        if category == "timeline" or category == "responsibility":
            continue
        if lowered.startswith("pages:"):
            pages = title.split(":", 1)[1].strip()
            add(f"{pages} pages are implemented.")
            continue
        if lowered.startswith("technology:"):
            tech = title.split(":", 1)[1].strip()
            add(f"The project is built with {tech}.")
            continue
        if "payment" in lowered:
            add("Agreed payment functionality is tested and works as expected.")
            continue
        if "product page" in lowered or "catalogue" in lowered or "catalog" in lowered:
            add("The product catalogue works and product pages are accessible.")
            continue
        if "mobile" in lowered or "responsive" in lowered:
            add("The website works at the agreed mobile screen sizes.")
            continue
        if lowered.startswith("blog"):
            add("The blog is implemented and reviewed with the client.")
            continue
        if category == "project_type":
            if "app" in lowered:
                add("The app is implemented on the agreed platforms.")
            elif "platform" in lowered:
                add("The platform is implemented and reviewed with the client.")
            else:
                add("Required website pages are implemented.")
            continue
        if category == "feature":
            add(f"{title} is implemented and reviewed with the client.")

    add("Client approves the final deliverables.")
    return [
        AcceptanceCriterion(criterion=text)
        for text in criteria
    ]


# ---------------------------------------------------------------------------
# Checklist
# ---------------------------------------------------------------------------


def _confirm_task(title: str) -> str:
    cleaned = normalize_whitespace(title)
    if not cleaned:
        return "Confirm open item"
    first = cleaned.split(" ", 1)[0]
    if first.isupper():
        return f"Confirm {cleaned}"
    return f"Confirm {cleaned[0].lower() + cleaned[1:]}"


def derive_checklist(analysis: AnalysisData) -> list[ChecklistItem]:
    items: list[ChecklistItem] = []
    covered: set[str] = set()

    def add(
        task: str,
        description: str = "",
        source: str = "confirmed",
        related_id: Optional[str] = None,
    ) -> None:
        cleaned = normalize_whitespace(task)
        if not cleaned:
            return
        if any(item.task.casefold() == cleaned.casefold() for item in items):
            return
        items.append(
            ChecklistItem(
                task=cleaned,
                description=normalize_whitespace(description),
                status="not_started",
                source_classification=normalize_checklist_source(source),
                related_finding_id=related_id,
            )
        )

    for finding in analysis.confirmed:
        title = normalize_whitespace(finding.title)
        lowered = title.lower()
        category = (finding.category or "general").lower()
        if category == "timeline" or category == "responsibility":
            continue
        if category == "project_type":
            covered.add(finding.id)
            if "app" in lowered:
                add(
                    "Plan app structure and screens",
                    f"Based on the confirmed requirement: {title}.",
                    "confirmed",
                    finding.id,
                )
            elif "website" in lowered or "e-commerce" in lowered or "portfolio" in lowered:
                add(
                    "Create website structure and plan pages",
                    f"Based on the confirmed requirement: {title}.",
                    "confirmed",
                    finding.id,
                )
            else:
                add(
                    "Plan platform structure and core features",
                    f"Based on the confirmed requirement: {title}.",
                    "confirmed",
                    finding.id,
                )
            continue
        if lowered.startswith("pages:"):
            covered.add(finding.id)
            pages = title.split(":", 1)[1].strip()
            add(
                f"Implement {pages} pages",
                "Build each confirmed page with the agreed content and layout.",
                "confirmed",
                finding.id,
            )
            continue
        if lowered.startswith("technology:"):
            covered.add(finding.id)
            tech = title.split(":", 1)[1].strip()
            add(
                f"Set up the project using {tech}",
                "Use the technology explicitly requested by the client.",
                "confirmed",
                finding.id,
            )
            continue
        if "product page" in lowered or "catalogue" in lowered or "catalog" in lowered:
            covered.add(finding.id)
            add(
                "Implement product catalogue and product pages",
                finding.description or "Build the product listing and product detail pages.",
                "confirmed",
                finding.id,
            )
            continue
        if "payment" in lowered and "provider" not in lowered:
            covered.add(finding.id)
            provider_unknown = any("payment" in m.title.lower() for m in analysis.missing)
            add(
                "Implement agreed payment functionality",
                "Confirm the payment provider and payment methods first."
                if provider_unknown
                else "Implement the payment functionality requested by the client.",
                "to_be_confirmed" if provider_unknown else "confirmed",
                finding.id,
            )
            continue
        if "mobile" in lowered or "responsive" in lowered:
            covered.add(finding.id)
            add(
                "Build responsive layouts for mobile",
                finding.description or "Make the website work well on mobile devices.",
                "confirmed",
                finding.id,
            )
            add(
                "Test the website on mobile screen sizes",
                "Check key pages and user flows on the agreed mobile screen sizes.",
                "confirmed",
                finding.id,
            )
            continue
        if lowered.startswith("blog"):
            covered.add(finding.id)
            add("Implement the blog", finding.description or "Build the confirmed blog.", "confirmed", finding.id)
            continue

    # Remaining confirmed requirements become explicit deliverables.
    for finding in analysis.confirmed:
        if finding.id in covered:
            continue
        category = (finding.category or "general").lower()
        if category in {"timeline", "responsibility", "integration"}:
            continue
        add(
            f"Deliver: {finding.title}",
            finding.description,
            "confirmed",
            finding.id,
        )
        covered.add(finding.id)

    # Unconfirmed items become confirmation tasks, not implementation tasks.
    for finding in analysis.unclear:
        add(
            _confirm_task(finding.title),
            finding.suggested_question or finding.reason,
            "to_be_confirmed",
            finding.id,
        )
    for finding in analysis.missing:
        if finding.priority == "low":
            continue
        add(
            _confirm_task(finding.title),
            finding.suggested_question or finding.reason,
            "to_be_confirmed",
            finding.id,
        )
    for finding in analysis.potential_contradictions:
        title = re.sub(r"^potential contradiction:\s*", "", finding.title, flags=re.IGNORECASE)
        add(
            f"Clarify {title}" if title else "Clarify potential contradiction",
            finding.suggested_question or finding.explanation,
            "to_be_confirmed",
            finding.id,
        )

    add(
        "Review final deliverables with the client",
        "Walk through the completed work and collect client approval.",
        "suggested",
    )
    return items


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------


def derive_questions(analysis: AnalysisData) -> list[ClientQuestion]:
    questions: list[ClientQuestion] = []
    seen: set[str] = set()

    def add(question: str, reason: str, priority: str, related: Optional[str], finding_id: Optional[str]) -> None:
        cleaned = normalize_whitespace(question)
        key = cleaned.casefold().rstrip("?.! ")
        if not cleaned or key in seen:
            return
        seen.add(key)
        questions.append(
            ClientQuestion(
                question=cleaned,
                reason=normalize_whitespace(reason) or "Clarifies an unresolved point in the request.",
                priority=normalize_priority(priority),
                related_requirement=normalize_whitespace(related or "") or None,
                related_finding_id=finding_id,
            )
        )

    for finding in analysis.unclear:
        add(
            finding.suggested_question
            or f'Could you clarify the details for "{finding.title}"?',
            f"Clarifies the unclear requirement: {finding.title}.",
            "medium",
            finding.title,
            finding.id,
        )
    for finding in analysis.missing:
        add(
            finding.suggested_question
            or f"Could you clarify {normalize_whitespace(finding.title).lower()}?",
            finding.reason or f"{finding.title} was not provided in the request.",
            finding.priority,
            finding.title,
            finding.id,
        )
    for finding in analysis.potential_contradictions:
        add(
            finding.suggested_question
            or f"Could you clarify the potential contradiction: {finding.title.lower()}?",
            finding.explanation,
            finding.priority,
            finding.title,
            finding.id,
        )
    return questions


def sort_and_group_questions(
    questions: Iterable[ClientQuestion],
) -> tuple[list[ClientQuestion], list[ClientQuestion], list[ClientQuestion], list[ClientQuestion]]:
    """Deduplicate, sort by priority (high, medium, low) and assign Q IDs."""
    deduped: list[ClientQuestion] = []
    seen: set[str] = set()
    for question in questions:
        cleaned = normalize_whitespace(question.question)
        key = cleaned.casefold().rstrip("?.! ")
        if not cleaned or key in seen:
            continue
        seen.add(key)
        deduped.append(
            question.model_copy(
                update={
                    "question": cleaned,
                    "priority": normalize_priority(question.priority),
                    "reason": normalize_whitespace(question.reason or ""),
                    "related_requirement": normalize_whitespace(question.related_requirement or "")
                    or None,
                }
            )
        )
    deduped.sort(key=lambda item: PRIORITY_ORDER[item.priority])
    assigned = assign_ids(deduped, "Q")
    high = [q for q in assigned if q.priority == "high"]
    medium = [q for q in assigned if q.priority == "medium"]
    low = [q for q in assigned if q.priority == "low"]
    return assigned, high, medium, low


# ---------------------------------------------------------------------------
# Brief
# ---------------------------------------------------------------------------


def _scope_line(title: str, detail: str = "") -> str:
    title = normalize_whitespace(title)
    detail = normalize_whitespace(detail)
    if detail and detail.casefold() != title.casefold():
        return f"{title}: {detail}"
    return title


def format_timeline_lines(analysis: AnalysisData) -> list[str]:
    lines: list[str] = []

    def add(line: str) -> None:
        cleaned = normalize_whitespace(line)
        if cleaned and cleaned.casefold() not in {item.casefold() for item in lines}:
            lines.append(cleaned)

    for item in analysis.timeline:
        label = normalize_whitespace(item.item)
        if not label:
            continue
        if item.status == "confirmed" and item.date:
            if "deadline" in label.lower() or label.lower().startswith("project deadline"):
                add(f"Project deadline: {item.date}")
            else:
                add(f"{label}: {item.date}")
        elif item.status == "confirmed":
            add(label)
        else:
            if "deadline" in label.lower():
                add("Exact project deadline: To be confirmed.")
            else:
                add(f"{label}: To be confirmed.")
    if not lines:
        add("Exact project deadline: To be confirmed.")
    elif not any("deadline" in line.lower() for line in lines):
        # Keep the explicit "To be confirmed" deadline visible when no date is confirmed.
        has_confirmed_date = any(
            item.status == "confirmed" and item.date for item in analysis.timeline
        )
        if not has_confirmed_date:
            add("Exact project deadline: To be confirmed.")
    return lines


def derive_suggested_responsibilities(analysis: AnalysisData) -> list[ResponsibilityItem]:
    """Suggest client responsibilities from missing items (always marked suggested)."""
    suggestions: list[tuple[str, str]] = []

    missing_titles = " ".join(m.title.lower() for m in analysis.missing)
    if "payment" in missing_titles:
        suggestions.append(
            (
                "Confirm the payment provider and payment methods",
                "payment",
            )
        )
    if "design" in missing_titles:
        suggestions.append(("Share design references and brand guidelines", "design"))
    if "product" in missing_titles or "catalogue" in missing_titles:
        suggestions.append(("Provide product information, prices and images", "content"))
    elif "portfolio" in missing_titles:
        suggestions.append(("Provide portfolio text, project examples and images", "content"))
    elif "content" in missing_titles:
        suggestions.append(("Provide the content and images needed for the project", "content"))
    if "domain" in missing_titles or "hosting" in missing_titles:
        suggestions.append(("Provide domain and hosting access", "domain"))
    if "platform" in missing_titles:
        suggestions.append(("Confirm the target platforms for the project", "platform"))

    results: list[ResponsibilityItem] = []
    for text, _ in suggestions:
        if any(r.responsibility.casefold() == text.casefold() for r in results):
            continue
        results.append(
            ResponsibilityItem(
                party="client",
                responsibility=text,
                status="suggested",
            )
        )
    return results


def build_brief_from_analysis(analysis: AnalysisData) -> BriefDraft:
    """Build a structured brief deterministically from validated analysis data."""
    title = normalize_whitespace(analysis.project_title) or "Project Brief"
    overview = normalize_whitespace(analysis.project_overview)
    if not overview:
        titles = [normalize_whitespace(c.title) for c in analysis.confirmed[:5] if c.title]
        if titles:
            overview = "The client requested: " + "; ".join(titles) + "."
        else:
            overview = "The client's request does not yet describe the project scope in detail."
    objective = normalize_whitespace(analysis.project_objective) or (
        "To be confirmed with the client."
    )

    deliverables_source = analysis.deliverables or derive_deliverables(analysis)
    brief_deliverables: list[BriefDeliverable] = []
    for item in deliverables_source:
        description = normalize_whitespace(item.description)
        if item.classification == "to_be_confirmed":
            if "to be confirmed" not in description.lower():
                description = f"To be confirmed. {description}".strip()
            brief_deliverables.append(
                BriefDeliverable(
                    title=item.title,
                    description=description,
                    status="To be confirmed",
                )
            )
        else:
            brief_deliverables.append(
                BriefDeliverable(
                    title=item.title,
                    description=description,
                    status="Confirmed",
                )
            )

    responsibilities_source = analysis.responsibilities or derive_suggested_responsibilities(analysis)
    brief_responsibilities = [
        BriefResponsibility(
            responsibility=item.responsibility,
            status="Confirmed" if item.status == "confirmed" else "Suggested",
        )
        for item in responsibilities_source
    ]

    assumptions_and_dependencies: list[str] = []
    for assumption in analysis.assumptions:
        text = normalize_whitespace(assumption.description)
        if not text:
            continue
        if not text.lower().startswith(("suggested assumption", "assumption")):
            text = f"Suggested assumption: {text}"
        assumptions_and_dependencies.append(text)
    for dependency in analysis.dependencies:
        owner = f" (suggested owner: {dependency.suggested_owner})" if dependency.suggested_owner else ""
        label = (
            "Dependency (explicitly stated)"
            if dependency.status == "explicitly_stated"
            else "Dependency (suggested)"
        )
        assumptions_and_dependencies.append(
            f"{label}: {dependency.name} — {dependency.why_needed}{owner}"
        )

    criteria_source = analysis.acceptance_criteria or derive_acceptance_criteria(analysis)
    definition_of_done = _dedupe_keep_order(c.criterion for c in criteria_source)
    if not definition_of_done:
        definition_of_done = ["Client approves the final deliverables."]

    checklist_source = analysis.checklist or derive_checklist(analysis)
    checklist = [
        item.model_copy(
            update={
                "status": normalize_status(item.status),
                "source_classification": normalize_checklist_source(item.source_classification),
            }
        )
        for item in checklist_source
    ]

    return BriefDraft(
        project_title=title,
        project_overview=overview,
        project_objective=objective,
        confirmed_scope=[
            _scope_line(c.title, c.description) for c in analysis.confirmed if c.title.strip()
        ],
        unresolved_requirements=[
            _scope_line(u.title, u.reason) for u in analysis.unclear if u.title.strip()
        ],
        missing_information=[
            f"{m.title} ({m.priority} priority): {clip(m.reason, 220)}"
            for m in analysis.missing
            if m.title.strip()
        ],
        deliverables=brief_deliverables,
        timeline=format_timeline_lines(analysis),
        client_responsibilities=brief_responsibilities,
        assumptions_and_dependencies=assumptions_and_dependencies,
        definition_of_done=definition_of_done,
        checklist=checklist,
    )


def normalize_brief_draft(
    draft: BriefDraft,
    analysis: AnalysisData,
    *,
    fill_missing: bool = True,
) -> BriefDraft:
    """Enforce conservative labels and fill empty sections from the analysis."""
    base = build_brief_from_analysis(analysis)
    project_title = normalize_whitespace(draft.project_title) or base.project_title
    project_overview = normalize_whitespace(draft.project_overview) or base.project_overview
    project_objective = normalize_whitespace(draft.project_objective) or base.project_objective

    deliverables: list[BriefDeliverable] = []
    for item in draft.deliverables:
        title = normalize_whitespace(item.title)
        if not title:
            continue
        description = normalize_whitespace(item.description)
        status = "To be confirmed" if item.status == "To be confirmed" else "Confirmed"
        if status == "To be confirmed" and "to be confirmed" not in description.lower():
            description = f"To be confirmed. {description}".strip()
        deliverables.append(
            BriefDeliverable(title=title, description=description, status=status)
        )
    if not deliverables and fill_missing:
        deliverables = base.deliverables

    timeline_lines = _dedupe_keep_order(draft.timeline)
    if not timeline_lines:
        timeline_lines = base.timeline if fill_missing else []
    else:
        for lineno, line in enumerate(timeline_lines):
            if "asap" in line.lower() and "to be confirmed" not in line.lower():
                timeline_lines[lineno] = "Exact project deadline: To be confirmed."
                break

    responsibilities = [
        BriefResponsibility(
            responsibility=normalize_whitespace(item.responsibility) or item.responsibility,
            status="Confirmed" if item.status == "Confirmed" else "Suggested",
            notes=item.notes,
        )
        for item in draft.client_responsibilities
        if normalize_whitespace(item.responsibility)
    ]
    if not responsibilities and fill_missing:
        responsibilities = base.client_responsibilities

    assumptions = _dedupe_keep_order(draft.assumptions_and_dependencies)
    if not assumptions and fill_missing:
        assumptions = base.assumptions_and_dependencies

    definition = _dedupe_keep_order(draft.definition_of_done)
    if not definition and fill_missing:
        definition = base.definition_of_done

    checklist: list[ChecklistItem] = []
    confirmed_ids = {c.id for c in analysis.confirmed if c.id}
    seen_tasks: set[str] = set()
    for item in draft.checklist:
        task = normalize_whitespace(item.task)
        if not task:
            continue
        key = task.casefold()
        if key in seen_tasks:
            continue
        seen_tasks.add(key)
        source = normalize_checklist_source(item.source_classification)
        related = normalize_whitespace(item.related_finding_id or "") or None
        if source == "confirmed" and related and related not in confirmed_ids:
            source = "to_be_confirmed"
        checklist.append(
            item.model_copy(
                update={
                    "task": task,
                    "description": normalize_whitespace(item.description or ""),
                    "status": normalize_status(item.status),
                    "source_classification": source,
                    "related_finding_id": related,
                    "notes": normalize_whitespace(item.notes or "") or None,
                }
            )
        )
    if not checklist:
        checklist = base.checklist if fill_missing else []
    elif fill_missing:
        # Guarantee confirmation tasks for unresolved findings that are not linked yet.
        linked = {item.related_finding_id for item in checklist if item.related_finding_id}
        for derived in derive_checklist(analysis):
            if derived.source_classification != "to_be_confirmed":
                continue
            if not derived.related_finding_id or derived.related_finding_id in linked:
                continue
            key = derived.task.casefold()
            if key in seen_tasks:
                continue
            seen_tasks.add(key)
            linked.add(derived.related_finding_id)
            checklist.append(derived)

    return BriefDraft(
        project_title=project_title,
        project_overview=project_overview,
        project_objective=project_objective,
        confirmed_scope=_dedupe_keep_order(draft.confirmed_scope)
        or (base.confirmed_scope if fill_missing else []),
        unresolved_requirements=_dedupe_keep_order(draft.unresolved_requirements)
        or (base.unresolved_requirements if fill_missing else []),
        missing_information=_dedupe_keep_order(draft.missing_information)
        or (base.missing_information if fill_missing else []),
        deliverables=deliverables,
        timeline=timeline_lines,
        client_responsibilities=responsibilities,
        assumptions_and_dependencies=assumptions,
        definition_of_done=definition,
        checklist=checklist,
    )
