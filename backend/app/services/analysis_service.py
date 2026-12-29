"""Analysis, brief and question generation services."""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone

from pydantic import ValidationError

from app.config import Settings
from app.prompts.system_prompt import (
    ANALYSIS_SYSTEM_PROMPT,
    BRIEF_SYSTEM_PROMPT,
    QUESTIONS_SYSTEM_PROMPT,
    build_analysis_user_prompt,
    build_brief_user_prompt,
    build_questions_user_prompt,
)
from app.schemas.ai_output import (
    RawAnalysis,
    RawBrief,
    RawQuestions,
)
from app.schemas.analysis import (
    AcceptanceCriterion,
    AnalysisData,
    AnalysisMeta,
    AnalysisResponse,
    AnalysisSummary,
    AssumptionItem,
    ChecklistItem,
    ClientQuestion,
    ConfirmedFinding,
    ContradictionFinding,
    DeliverableItem,
    DependencyItem,
    GenerationMeta,
    MissingFinding,
    ResponsibilityItem,
    TimelineItem,
    UnclearFinding,
    VaguePhrase,
)
from app.schemas.brief import BriefDraft, BriefRequest, BriefResponse
from app.schemas.questions import QuestionsRequest, QuestionsResponse
from app.services.ai_provider import (
    AIProvider,
    AIProviderNotConfiguredError,
    AIResponseParseError,
)
from app.services.contradictions import (
    ai_mentions_pricing_conflict,
    detect_budget_scope_contradiction,
    detect_page_contradiction,
    detect_pricing_contradiction,
)
from app.services.derivation import (
    assign_ids,
    build_brief_from_analysis,
    derive_acceptance_criteria,
    derive_checklist,
    derive_deliverables,
    derive_questions,
    derive_suggested_responsibilities,
    normalize_brief_draft,
    normalize_checklist_source,
    normalize_priority,
    normalize_status,
    sort_and_group_questions,
)
from app.services.evidence import validate_evidence
from app.services.removals import apply_values, clean_exclusions, drop_items, drop_sentences, late_changes, mentions, removed_terms, scrub, strip_exclusions, superseded_values, trim_quotes
from app.services.quality import (
    add_deadline,
    add_plain_request,
    bad_shape,
    basic_gaps,
    demote_conflicts,
    drop_responsive,
    readable_dependencies,
    one_line_unknowns,
    polish_brief,
    show_deadline,
    slim_for_brief,
    strip_inventions,
    unique_tasks,
    widen_quotes,
)
from app.services.fallback_engine import (
    FALLBACK_MODEL_NAME,
    FALLBACK_NOTICE,
    FALLBACK_PROVIDER_NAME,
    run_fallback_analysis,
)
from app.services.rules import extract_explicit_deadline, find_asap_quote
from app.services.vague_detector import detect_vague_phrases
from app.utils.text_utils import normalize_whitespace

logger = logging.getLogger("briefready.analysis")


class InputValidationError(Exception):
    """Raised when the submitted request text fails validation."""


def validate_request_text(request_text: str, settings: Settings) -> str:
    """Validate request text without sending invalid input to the AI provider."""
    if not isinstance(request_text, str):
        raise InputValidationError("The request text must be text.")
    source = request_text.strip()
    if not source:
        raise InputValidationError("Please paste a client request before analysing.")
    if len(source) > settings.max_request_chars:
        raise InputValidationError(
            f"The request is too long. The maximum is {settings.max_request_chars:,} characters."
        )
    if len(source) < settings.min_request_chars:
        raise InputValidationError(
            "The request is too short. Please add more detail "
            f"(at least {settings.min_request_chars} characters)."
        )
    return source


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _norm_status_text(value: str | None) -> str:
    return (value or "").strip().lower().replace("-", "_").replace(" ", "_")


def _guess_title(source: str) -> str:
    if re.search(r"\b(?:e-?commerce|online\s+(?:shopping|store)|shopping\s+(?:website|site)|product\s+pages?)\b", source, re.I):
        return "E-commerce Website"
    if re.search(r"\bportfolio\b", source, re.I):
        return "Portfolio Website"
    if re.search(r"\b(?:mobile\s+app|app)\b", source, re.I):
        return "App Project"
    if re.search(r"\bsubscription\s+platform\b", source, re.I):
        return "Subscription Platform"
    if re.search(r"\b(?:website|web\s+site|landing\s+page)\b", source, re.I):
        return "Website Project"
    return "Client Project"


# ---------------------------------------------------------------------------
# Raw AI output -> draft models
# ---------------------------------------------------------------------------


def _draft_from_raw_analysis(raw: RawAnalysis) -> AnalysisData:
    confirmed = [
        ConfirmedFinding(
            title=r.title,
            description=r.description,
            source_quote=r.source_quote,
            category=r.category or "general",
        )
        for r in raw.confirmed
        if r.title.strip()
    ]
    unclear = [
        UnclearFinding(
            title=r.title,
            description=r.description,
            reason=r.reason,
            source_quote=r.source_quote or None,
            suggested_question=r.suggested_question,
            category=r.category or "general",
        )
        for r in raw.unclear
        if r.title.strip()
    ]
    missing = [
        MissingFinding(
            title=r.title,
            reason=r.reason,
            impact=r.impact,
            priority=normalize_priority(r.priority),
            suggested_question=r.suggested_question,
            category=r.category or "general",
        )
        for r in raw.missing
        if r.title.strip()
    ]
    vague = [
        VaguePhrase(
            phrase=r.phrase,
            explanation=r.explanation,
            needs_clarification=r.needs_clarification,
            suggested_question=r.suggested_question,
            related_requirement=r.related_requirement or None,
            source="ai",
        )
        for r in raw.vague_phrases
        if r.phrase.strip()
    ]
    contradictions = [
        ContradictionFinding(
            title=r.title or "Potential contradiction",
            statements=[s for s in r.statements if s.strip()],
            explanation=r.explanation,
            impact=r.impact,
            suggested_question=r.suggested_question,
            priority=normalize_priority(r.priority, default="high"),
        )
        for r in raw.potential_contradictions
        if (r.title.strip() or r.explanation.strip())
    ]
    dependencies = []
    for r in raw.dependencies:
        if not r.name.strip():
            continue
        explicit = _norm_status_text(r.status) in {"explicitly_stated", "explicit", "stated"}
        dependencies.append(
            DependencyItem(
                name=r.name,
                why_needed=r.why_needed,
                related_requirement=r.related_requirement or None,
                suggested_owner=r.suggested_owner or None,
                status="explicitly_stated" if explicit else "suggested",
                source_quote=r.source_quote or None,
            )
        )
    deliverables = []
    for r in raw.deliverables:
        if not r.title.strip():
            continue
        classification = (
            "confirmed"
            if _norm_status_text(r.classification) in {"confirmed", "explicit", "stated"}
            else "to_be_confirmed"
        )
        deliverables.append(
            DeliverableItem(
                title=r.title,
                description=r.description,
                classification=classification,
                related_finding_id=r.related_finding_id or None,
            )
        )
    timeline = []
    for r in raw.timeline:
        if not r.item.strip():
            continue
        status_text = _norm_status_text(r.status)
        if status_text in {"confirmed", "explicit", "stated"}:
            status_value = "confirmed"
        elif status_text in {"to_be_confirmed", "tbc", "unclear", "missing"}:
            status_value = "to_be_confirmed"
        else:
            status_value = "confirmed" if r.date.strip() else "to_be_confirmed"
        timeline.append(
            TimelineItem(
                item=r.item,
                date=r.date or None,
                status=status_value,
                source_quote=r.source_quote or None,
            )
        )
    responsibilities = []
    for r in raw.responsibilities:
        if not r.responsibility.strip():
            continue
        party_text = _norm_status_text(r.party)
        party = party_text if party_text in {"client", "developer", "shared"} else "other"
        status_value = (
            "confirmed" if _norm_status_text(r.status) in {"confirmed", "explicit", "stated"} else "suggested"
        )
        responsibilities.append(
            ResponsibilityItem(
                party=party,  # type: ignore[arg-type]
                responsibility=r.responsibility,
                status=status_value,  # type: ignore[arg-type]
                source_quote=r.source_quote or None,
            )
        )
    assumptions = [
        AssumptionItem(description=r.description)
        for r in raw.assumptions
        if r.description.strip()
    ]
    acceptance = [
        AcceptanceCriterion(criterion=r.criterion)
        for r in raw.acceptance_criteria
        if r.criterion.strip()
    ]
    checklist = []
    for r in raw.checklist:
        if not r.task.strip():
            continue
        checklist.append(
            ChecklistItem(
                task=r.task,
                description=r.description,
                status=normalize_status(r.status),  # type: ignore[arg-type]
                source_classification=normalize_checklist_source(r.source_classification),  # type: ignore[arg-type]
                related_finding_id=r.related_finding_id or None,
                notes=r.notes or None,
            )
        )
    questions = [
        ClientQuestion(
            question=r.question,
            reason=r.reason,
            priority=normalize_priority(r.priority),  # type: ignore[arg-type]
            related_requirement=r.related_requirement or None,
            related_finding_id=r.related_finding_id or None,
        )
        for r in raw.client_questions
        if r.question.strip()
    ]
    return AnalysisData(
        project_title=raw.project_title,
        project_overview=raw.project_overview,
        project_objective=raw.project_objective,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        vague_phrases=vague,
        potential_contradictions=contradictions,
        dependencies=dependencies,
        deliverables=deliverables,
        timeline=timeline,
        responsibilities=responsibilities,
        assumptions=assumptions,
        acceptance_criteria=acceptance,
        checklist=checklist,
        client_questions=questions,
    )


# ---------------------------------------------------------------------------
# Analysis post-processing
# ---------------------------------------------------------------------------


def _merge_vague_phrases(
    draft_vague: list[VaguePhrase], source_text: str
) -> list[VaguePhrase]:
    rule_based = detect_vague_phrases(source_text)
    merged: list[VaguePhrase] = list(rule_based)
    rule_keys = [normalize_whitespace(v.phrase).casefold() for v in rule_based]
    seen_ai: set[str] = set()

    for item in draft_vague:
        phrase = normalize_whitespace(item.phrase)
        if not phrase:
            continue
        key = phrase.casefold()
        if key in seen_ai:
            continue
        # Skip AI entries already covered by a rule-based phrase (or vice versa).
        duplicate = any(rk and (rk in key or key in rk) for rk in rule_keys)
        if duplicate:
            continue
        seen_ai.add(key)
        explanation = normalize_whitespace(item.explanation) or "This phrase is subjective or undefined."
        needs = (
            normalize_whitespace(item.needs_clarification)
            or "More specific details are needed from the client."
        )
        question = (
            normalize_whitespace(item.suggested_question)
            or f'Could you clarify what you mean by "{phrase}"?'
        )
        merged.append(
            VaguePhrase(
                phrase=phrase,
                explanation=explanation,
                needs_clarification=needs,
                suggested_question=question,
                related_requirement=normalize_whitespace(item.related_requirement or "") or None,
                source="ai",
            )
        )
    return assign_ids(merged, "V")


def _merge_contradictions(
    draft_contradictions: list[ContradictionFinding], source_text: str
) -> list[ContradictionFinding]:
    ai_items: list[ContradictionFinding] = []
    for item in draft_contradictions:
        title = normalize_whitespace(item.title) or "Potential contradiction"
        if not title.lower().startswith("potential contradiction"):
            title = f"Potential contradiction: {title}"
        explanation = normalize_whitespace(item.explanation)
        if not explanation:
            continue
        ai_items.append(
            ContradictionFinding(
                title=title,
                statements=[normalize_whitespace(s) for s in item.statements if normalize_whitespace(s)],
                explanation=explanation,
                impact=normalize_whitespace(item.impact)
                or "This conflict can change the scope and must be clarified before work starts.",
                suggested_question=normalize_whitespace(item.suggested_question)
                or "Could you clarify which of these statements should guide the project?",
                priority=normalize_priority(item.priority, default="high"),  # type: ignore[arg-type]
            )
        )

    rule_item = detect_pricing_contradiction(source_text)
    merged: list[ContradictionFinding] = []
    if rule_item and not any(ai_mentions_pricing_conflict(item) for item in ai_items):
        merged.append(rule_item)
    merged.extend(ai_items)
    page_item = detect_page_contradiction(source_text)
    if page_item and not any("page" in item.title.lower() for item in ai_items):
        merged.append(page_item)
    return assign_ids(merged, "X")


def _normalize_deliverables(
    draft_deliverables: list[DeliverableItem],
    unresolved_ids: set[str],
) -> list[DeliverableItem]:
    result: list[DeliverableItem] = []
    seen: set[str] = set()
    for item in draft_deliverables:
        title = normalize_whitespace(item.title)
        if not title:
            continue
        key = title.casefold()
        if key in seen:
            continue
        seen.add(key)
        description = normalize_whitespace(item.description)
        classification = "confirmed" if item.classification == "confirmed" else "to_be_confirmed"
        related = normalize_whitespace(item.related_finding_id or "") or None
        if classification == "confirmed" and related and related in unresolved_ids:
            classification = "to_be_confirmed"
            if "to be confirmed" not in description.lower():
                description = f"To be confirmed. {description}".strip()
        if classification == "to_be_confirmed" and not description:
            description = "To be confirmed."
        result.append(
            DeliverableItem(
                title=title,
                description=description,
                classification=classification,  # type: ignore[arg-type]
                related_finding_id=related,
            )
        )
    return result


def _normalize_checklist(
    draft_items: list[ChecklistItem],
    confirmed_ids: set[str],
    derived_source: AnalysisData,
) -> list[ChecklistItem]:
    items: list[ChecklistItem] = []
    seen_tasks: set[str] = set()

    for item in draft_items:
        task = normalize_whitespace(item.task)
        if not task:
            continue
        key = task.casefold()
        if key in seen_tasks:
            continue
        seen_tasks.add(key)
        status = normalize_status(item.status)
        source = normalize_checklist_source(item.source_classification)
        related = normalize_whitespace(item.related_finding_id or "") or None
        if source == "confirmed" and related and related not in confirmed_ids:
            source = "to_be_confirmed"
        items.append(
            ChecklistItem(
                task=task,
                description=normalize_whitespace(item.description),
                status=status,  # type: ignore[arg-type]
                source_classification=source,  # type: ignore[arg-type]
                related_finding_id=related,
                notes=normalize_whitespace(item.notes or "") or None,
            )
        )

    if not items:
        items = derive_checklist(derived_source)
    else:
        # Guarantee that unresolved findings have confirmation tasks.
        linked = {item.related_finding_id for item in items if item.related_finding_id}
        for derived in derive_checklist(derived_source):
            if derived.source_classification != "to_be_confirmed":
                continue
            if not derived.related_finding_id or derived.related_finding_id in linked:
                continue
            key = derived.task.casefold()
            if key in seen_tasks:
                continue
            seen_tasks.add(key)
            linked.add(derived.related_finding_id)
            items.append(derived)
    return assign_ids(items, "K")


def _normalize_questions(
    draft_questions: list[ClientQuestion],
    derived_source: AnalysisData,
) -> list[ClientQuestion]:
    questions: list[ClientQuestion] = []
    for item in draft_questions:
        text = normalize_whitespace(item.question)
        if not text:
            continue
        questions.append(
            ClientQuestion(
                question=text,
                reason=normalize_whitespace(item.reason)
                or "Clarifies an unresolved point in the request.",
                priority=normalize_priority(item.priority),  # type: ignore[arg-type]
                related_requirement=normalize_whitespace(item.related_requirement or "") or None,
                related_finding_id=normalize_whitespace(item.related_finding_id or "") or None,
            )
        )
    existing_ids = {q.related_finding_id for q in questions if q.related_finding_id}
    for derived in derive_questions(derived_source):
        if derived.related_finding_id and derived.related_finding_id in existing_ids:
            continue
        questions.append(derived)
    return questions


def postprocess_analysis(
    draft: AnalysisData,
    source_text: str,
    *,
    provider: AIProvider,
    engine: str,
) -> AnalysisResponse:
    """Validate evidence, merge rule-based findings, derive linked outputs and compute counts."""
    warnings: list[str] = []
    evidence = validate_evidence(draft, source_text)
    confirmed = list(evidence.confirmed)
    unclear = list(evidence.unclear)
    missing = list(evidence.missing)
    timeline = list(evidence.timeline)
    responsibilities = list(evidence.responsibilities)
    dependencies = list(evidence.dependencies)
    verified = evidence.verified
    rejected = evidence.rejected
    warnings.extend(evidence.warnings)

    # Safety net: an explicit date stated as the deadline must appear in the timeline.
    has_confirmed_date = any(t.status == "confirmed" and t.date for t in timeline)
    if not has_confirmed_date:
        explicit = extract_explicit_deadline(source_text)
        if explicit:
            sentence, date_text = explicit
            timeline.append(
                TimelineItem(
                    item="Project deadline",
                    date=date_text,
                    status="confirmed",
                    source_quote=sentence,
                )
            )
            verified += 1
            if not any("deadline" in c.title.lower() for c in confirmed):
                confirmed.append(
                    ConfirmedFinding(
                        title="Project deadline",
                        description=f"The client stated the project deadline as {date_text}.",
                        source_quote=sentence,
                        category="timeline",
                        evidence_status="verified",
                    )
                )

    # ASAP only creates a "to be confirmed" deadline item when no exact date exists.
    if not any(t.status == "confirmed" and t.date for t in timeline):
        asap_quote = find_asap_quote(source_text)
        if asap_quote and not any(
            "deadline" in t.item.lower() or "asap" in t.item.lower() for t in timeline
        ):
            timeline.append(
                TimelineItem(
                    item="Exact project deadline",
                    date=None,
                    status="to_be_confirmed",
                    source_quote=asap_quote,
                )
            )

    vague_phrases = _merge_vague_phrases(draft.vague_phrases, source_text)
    potential_contradictions = _merge_contradictions(
        draft.potential_contradictions, source_text
    )

    assumptions: list[AssumptionItem] = []
    seen_assumptions: set[str] = set()
    for item in draft.assumptions:
        text = normalize_whitespace(item.description)
        if not text or text.casefold() in seen_assumptions:
            continue
        seen_assumptions.add(text.casefold())
        assumptions.append(AssumptionItem(description=text))

    # Assign IDs before deriving outputs that reference findings.
    confirmed = assign_ids(confirmed, "C")
    unclear = assign_ids(unclear, "U")
    missing = assign_ids(missing, "M")
    dependencies = assign_ids(dependencies, "D")
    timeline = assign_ids(timeline, "T")
    responsibilities = assign_ids(responsibilities, "R")
    assumptions = assign_ids(assumptions, "A")

    partial = AnalysisData(
        project_title=normalize_whitespace(draft.project_title),
        project_overview=normalize_whitespace(draft.project_overview),
        project_objective=normalize_whitespace(draft.project_objective),
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        vague_phrases=vague_phrases,
        potential_contradictions=potential_contradictions,
        dependencies=dependencies,
        deliverables=[],
        timeline=timeline,
        responsibilities=responsibilities,
        assumptions=assumptions,
        acceptance_criteria=[],
        checklist=[],
        client_questions=[],
    )

    unresolved_ids = {u.id for u in unclear} | {m.id for m in missing}
    deliverables = _normalize_deliverables(draft.deliverables, unresolved_ids)
    if not deliverables:
        deliverables = derive_deliverables(partial)

    if not responsibilities:
        responsibilities = assign_ids(derive_suggested_responsibilities(partial), "R")

    criteria: list[AcceptanceCriterion] = []
    seen_criteria: set[str] = set()
    for item in draft.acceptance_criteria:
        text = normalize_whitespace(item.criterion)
        if text and text.casefold() not in seen_criteria:
            seen_criteria.add(text.casefold())
            criteria.append(AcceptanceCriterion(criterion=text))
    if not criteria:
        criteria = derive_acceptance_criteria(partial)
    acceptance_criteria = assign_ids(criteria, "AC")

    partial = partial.model_copy(
        update={
            "deliverables": deliverables,
            "responsibilities": responsibilities,
            "acceptance_criteria": acceptance_criteria,
        }
    )

    confirmed_ids = {c.id for c in confirmed}
    checklist = _normalize_checklist(draft.checklist, confirmed_ids, partial)
    questions_all, _, _, _ = sort_and_group_questions(
        _normalize_questions(draft.client_questions, partial)
    )
    deliverables = assign_ids(deliverables, "DL")

    project_title = normalize_whitespace(draft.project_title) or _guess_title(source_text)
    project_overview = normalize_whitespace(draft.project_overview)
    if not project_overview:
        scope_titles = [
            c.title for c in confirmed if (c.category or "").lower() not in {"timeline", "responsibility"}
        ]
        if scope_titles:
            project_overview = "The client requested: " + "; ".join(scope_titles) + "."
        else:
            project_overview = (
                "The client's request does not yet describe the project scope in detail."
            )
    project_objective = (
        normalize_whitespace(draft.project_objective) or "To be confirmed with the client."
    )

    removed = removed_terms(source_text)
    if removed:
        confirmed = [f for f in confirmed if not mentions(f.title, removed)]
        unclear = [f for f in unclear if not mentions(f.title, removed)]
        deliverables = [d for d in deliverables if not mentions(d.title, removed)]
        project_title = scrub(project_title, removed)
        project_overview = scrub(project_overview, removed)
        project_objective = scrub(project_objective, removed)
        project_overview = drop_sentences(project_overview, removed)
        project_objective = drop_sentences(project_objective, removed)
        confirmed = trim_quotes(confirmed, removed)
        confirmed = clean_exclusions(confirmed, removed)
        deliverables = clean_exclusions(deliverables, removed)
        project_objective = strip_exclusions(project_objective, removed)
        project_overview = strip_exclusions(project_overview, removed)
        checklist = drop_items(checklist, removed)
        responsibilities = drop_items(responsibilities, removed)
        assumptions = drop_items(assumptions, removed)
        acceptance_criteria = drop_items(acceptance_criteria, removed)
        dependencies = drop_items(dependencies, removed)
        questions_all = drop_items(questions_all, removed)

    replaced = superseded_values(source_text)
    if replaced:
        confirmed = apply_values(confirmed, replaced, source_text)
        deliverables = apply_values(deliverables, replaced, source_text)
        timeline = apply_values(timeline, replaced, source_text)
        checklist = apply_values(checklist, replaced, source_text)

    confirmed, unclear = demote_conflicts(confirmed, unclear, potential_contradictions, source_text)
    confirmed = add_plain_request(confirmed, unclear, source_text)
    clash = detect_budget_scope_contradiction(source_text)
    if clash and not any("budget" in c.title.lower() for c in potential_contradictions):
        potential_contradictions = [*potential_contradictions, clash.model_copy(update={"id": "X801"})]
    potential_contradictions = list(potential_contradictions) + [
        ContradictionFinding(
            id=f"X9{n:02d}",
            title=f"Changed during the thread: {old} to {new}",
            statements=[old, new],
            explanation=f"An earlier message said {old}; a later one says {new}.",
            impact="Work planned around the earlier value may need to change.",
            suggested_question=f"Please confirm that {new} is final.",
            priority="high",
        )
        for n, (old, new) in enumerate(late_changes(source_text), 1)
    ]
    confirmed = add_deadline(confirmed, unclear, source_text)
    unclear, unknowns = one_line_unknowns(unclear, source_text)
    missing = strip_inventions([*missing, *unknowns], source_text)
    if len(confirmed) >= 4:  # a detailed request
        missing, questions_all = basic_gaps(missing, questions_all, source_text)
    deliverables = strip_inventions(deliverables, source_text)
    assumptions = strip_inventions(assumptions, source_text)
    responsibilities = strip_inventions(responsibilities, source_text)
    acceptance_criteria = strip_inventions(acceptance_criteria, source_text)
    checklist = unique_tasks(strip_inventions(checklist, source_text))
    if "responsive" not in source_text.lower():
        project_title = drop_responsive(project_title)
        project_overview = drop_responsive(project_overview)
        project_objective = drop_responsive(project_objective)
    if project_objective.lower().replace("_", " ").startswith("to be confirmed"):
        project_objective = "To be confirmed with the client."
    confirmed = strip_inventions(widen_quotes(confirmed, source_text), source_text)
    questions_all = strip_inventions(questions_all, source_text)
    dependencies = strip_inventions(dependencies, source_text)
    dependencies = readable_dependencies(dependencies, [*confirmed, *unclear])
    vague_phrases = readable_dependencies(vague_phrases, [*confirmed, *unclear])
    project_overview = re.sub(r"\s*Source quote:.*", "", project_overview).strip() or project_overview

    summary = AnalysisSummary(
        total_confirmed=len(confirmed),
        total_unclear=len(unclear),
        total_missing=len(missing),
        total_questions=len(questions_all),
        total_vague_phrases=len(vague_phrases),
        total_contradictions=len(potential_contradictions),
        total_dependencies=len(dependencies),
        total_checklist_items=len(checklist),
        needs_clarification=bool(unclear or missing or potential_contradictions),
    )

    if engine == "development_fallback":
        meta = AnalysisMeta(
            provider=FALLBACK_PROVIDER_NAME,
            model=FALLBACK_MODEL_NAME,
            engine="development_fallback",
            is_ai_generated=False,
            fallback_notice=FALLBACK_NOTICE,
            analysed_at=_now(),
            evidence_quotes_verified=verified,
            evidence_quotes_rejected=rejected,
            warnings=warnings,
        )
    else:
        meta = AnalysisMeta(
            provider=provider.name,
            model=provider.model,
            engine="ai",
            is_ai_generated=True,
            fallback_notice=None,
            analysed_at=_now(),
            evidence_quotes_verified=verified,
            evidence_quotes_rejected=rejected,
            warnings=warnings,
        )

    return AnalysisResponse(
        project_title=project_title,
        project_overview=project_overview,
        project_objective=project_objective,
        confirmed=confirmed,
        unclear=unclear,
        missing=missing,
        vague_phrases=vague_phrases,
        potential_contradictions=potential_contradictions,
        dependencies=dependencies,
        deliverables=deliverables,
        timeline=timeline,
        responsibilities=responsibilities,
        assumptions=assumptions,
        acceptance_criteria=acceptance_criteria,
        checklist=checklist,
        client_questions=questions_all,
        removed_requirements=removed,
        summary=summary,
        meta=meta,
    )


# ---------------------------------------------------------------------------
# Public service entry points
# ---------------------------------------------------------------------------


async def analyze_request(
    request_text: str,
    *,
    settings: Settings,
    provider: AIProvider,
) -> AnalysisResponse:
    source = validate_request_text(request_text, settings)
    try:
        raw_data = await provider.complete_json(
            ANALYSIS_SYSTEM_PROMPT, build_analysis_user_prompt(source)
        )
    except AIProviderNotConfiguredError:
        if not settings.ai_allow_dev_fallback:
            raise
        logger.info("No AI provider configured; using labelled development fallback engine.")
        draft = run_fallback_analysis(source)
        return postprocess_analysis(
            draft, source, provider=provider, engine="development_fallback"
        )

    if bad_shape(raw_data):
        raise AIResponseParseError(detail="Analysis lists had the wrong type")

    try:
        raw = RawAnalysis.model_validate(raw_data)
    except ValidationError as exc:
        logger.warning("AI analysis output failed schema validation: %s", exc.error_count())
        raise AIResponseParseError(
            detail=f"Analysis schema validation failed with {exc.error_count()} errors"
        ) from exc

    draft = _draft_from_raw_analysis(raw)
    return postprocess_analysis(draft, source, provider=provider, engine="ai")


def _brief_from_raw(raw: RawBrief) -> BriefDraft:
    deliverables = []
    for item in raw.deliverables:
        title = normalize_whitespace(item.title)
        if not title:
            continue
        status = (
            "Confirmed"
            if _norm_status_text(item.classification) in {"confirmed", "explicit", "stated"}
            else "To be confirmed"
        )
        deliverables.append(
            {
                "title": title,
                "description": normalize_whitespace(item.description),
                "status": status,
            }
        )
    responsibilities = []
    for item in raw.client_responsibilities:
        text = normalize_whitespace(item.responsibility)
        if not text:
            continue
        status = (
            "Confirmed"
            if _norm_status_text(item.status) in {"confirmed", "explicit", "stated"}
            else "Suggested"
        )
        responsibilities.append(
            {
                "responsibility": text,
                "status": status,
                "notes": normalize_whitespace(item.notes) or None,
            }
        )
    checklist = []
    for item in raw.checklist:
        task = normalize_whitespace(item.task)
        if not task:
            continue
        checklist.append(
            ChecklistItem(
                task=task,
                description=normalize_whitespace(item.description),
                status=normalize_status(item.status),  # type: ignore[arg-type]
                source_classification=normalize_checklist_source(item.source_classification),  # type: ignore[arg-type]
                related_finding_id=normalize_whitespace(item.related_finding_id or "") or None,
                notes=normalize_whitespace(item.notes or "") or None,
            )
        )
    return BriefDraft(
        project_title=normalize_whitespace(raw.project_title),
        project_overview=normalize_whitespace(raw.project_overview),
        project_objective=normalize_whitespace(raw.project_objective),
        confirmed_scope=[s for s in raw.confirmed_scope if s.strip()],
        unresolved_requirements=[s for s in raw.unresolved_requirements if s.strip()],
        missing_information=[s for s in raw.missing_information if s.strip()],
        deliverables=deliverables,  # type: ignore[arg-type]
        timeline=[s for s in raw.timeline if s.strip()],
        client_responsibilities=responsibilities,  # type: ignore[arg-type]
        assumptions_and_dependencies=[s for s in raw.assumptions_and_dependencies if s.strip()],
        definition_of_done=[s for s in raw.definition_of_done if s.strip()],
        checklist=checklist,
    )


def _generation_meta(
    provider: AIProvider,
    engine: str,
    *,
    notice: str | None = None,
) -> GenerationMeta:
    if engine == "ai":
        return GenerationMeta(
            provider=provider.name,
            model=provider.model,
            engine="ai",
            is_ai_generated=True,
            fallback_notice=None,
            generated_at=_now(),
        )
    if engine == "development_fallback":
        return GenerationMeta(
            provider=FALLBACK_PROVIDER_NAME,
            model=FALLBACK_MODEL_NAME,
            engine="development_fallback",
            is_ai_generated=False,
            fallback_notice=notice or FALLBACK_NOTICE,
            generated_at=_now(),
        )
    return GenerationMeta(
        provider="user-preserved",
        model="user-edits",
        engine="preserved",
        is_ai_generated=False,
        fallback_notice=None,
        generated_at=_now(),
    )


async def generate_brief(
    payload: BriefRequest,
    *,
    settings: Settings,
    provider: AIProvider,
) -> BriefResponse:
    analysis = payload.analysis
    instructions = (payload.instructions or "").strip()

    # Preserve user edits when no refinement instruction is given.
    if payload.current_brief is not None and not instructions:
        draft = normalize_brief_draft(payload.current_brief, analysis, fill_missing=False)
        return BriefResponse(
            **draft.model_dump(), meta=_generation_meta(provider, "preserved")
        )

    analysis_dump = analysis.model_dump(mode="json")
    current_dump = (
        payload.current_brief.model_dump(mode="json") if payload.current_brief else None
    )

    try:
        raw_data = await provider.complete_json(
            BRIEF_SYSTEM_PROMPT,
            build_brief_user_prompt(slim_for_brief(analysis_dump), instructions or None, current_dump),
        )
    except AIProviderNotConfiguredError:
        if not settings.ai_allow_dev_fallback:
            raise
        logger.info("No AI provider configured; building brief with development fallback engine.")
        draft = build_brief_from_analysis(analysis)
        return BriefResponse(
            **draft.model_dump(),
            meta=_generation_meta(provider, "development_fallback"),
        )

    try:
        raw = RawBrief.model_validate(raw_data)
    except ValidationError as exc:
        logger.warning("AI brief output failed schema validation: %s", exc.error_count())
        raise AIResponseParseError(
            detail=f"Brief schema validation failed with {exc.error_count()} errors"
        ) from exc

    draft = normalize_brief_draft(_brief_from_raw(raw), analysis)
    draft.timeline = show_deadline(draft.timeline, analysis.confirmed)
    draft = polish_brief(draft, analysis.confirmed)
    return BriefResponse(**draft.model_dump(), meta=_generation_meta(provider, "ai"))


def _normalize_current_questions(
    current: list[ClientQuestion],
) -> list[ClientQuestion]:
    result: list[ClientQuestion] = []
    for item in current:
        question = normalize_whitespace(item.question)
        if not question:
            continue
        result.append(
            item.model_copy(
                update={
                    "question": question,
                    "reason": normalize_whitespace(item.reason)
                    or "Clarifies an unresolved point in the request.",
                    "priority": normalize_priority(item.priority),
                }
            )
        )
    return result


async def generate_questions(
    payload: QuestionsRequest,
    *,
    settings: Settings,
    provider: AIProvider,
) -> QuestionsResponse:
    analysis = payload.analysis
    instructions = (payload.instructions or "").strip()

    if payload.current_questions is not None and not instructions:
        all_q, high, medium, low = sort_and_group_questions(
            _normalize_current_questions(payload.current_questions)
        )
        return QuestionsResponse(
            high=high,
            medium=medium,
            low=low,
            total=len(all_q),
            meta=_generation_meta(provider, "preserved"),
        )

    analysis_dump = analysis.model_dump(mode="json")
    current_dump = (
        [q.model_dump(mode="json") for q in payload.current_questions]
        if payload.current_questions
        else None
    )

    try:
        raw_data = await provider.complete_json(
            QUESTIONS_SYSTEM_PROMPT,
            build_questions_user_prompt(analysis_dump, instructions or None, current_dump),
        )
    except AIProviderNotConfiguredError:
        if not settings.ai_allow_dev_fallback:
            raise
        logger.info("No AI provider configured; generating questions with development fallback engine.")
        qlist = list(analysis.client_questions) + derive_questions(analysis)
        all_q, high, medium, low = sort_and_group_questions(qlist)
        return QuestionsResponse(
            high=high,
            medium=medium,
            low=low,
            total=len(all_q),
            meta=_generation_meta(provider, "development_fallback"),
        )

    try:
        raw = RawQuestions.model_validate(raw_data)
    except ValidationError as exc:
        logger.warning("AI questions output failed schema validation: %s", exc.error_count())
        raise AIResponseParseError(
            detail=f"Questions schema validation failed with {exc.error_count()} errors"
        ) from exc

    raw_questions = [
        ClientQuestion(
            question=r.question,
            reason=r.reason,
            priority=normalize_priority(r.priority),  # type: ignore[arg-type]
            related_requirement=r.related_requirement or None,
            related_finding_id=r.related_finding_id or None,
        )
        for r in raw.all_questions()
        if r.question.strip()
    ]
    qlist = _normalize_questions(raw_questions, analysis)
    all_q, high, medium, low = sort_and_group_questions(qlist)
    return QuestionsResponse(
        high=high,
        medium=medium,
        low=low,
        total=len(all_q),
        meta=_generation_meta(provider, "ai"),
    )
