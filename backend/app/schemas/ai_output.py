"""Tolerant Pydantic models for raw AI output.

LLM responses can vary in key names and can include null or loosely typed
values. These models accept common variants and leave strict validation and
business rules to the service layer.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal, Optional

from pydantic import AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field

from app.schemas.analysis import Priority


def _to_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return "; ".join(_to_text(item) for item in value if _to_text(item))
    if isinstance(value, dict):
        return "; ".join(
            f"{key}: {_to_text(item)}" for key, item in value.items() if _to_text(item)
        )
    return ""


def _to_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        cleaned = value.strip()
        return [cleaned] if cleaned else []
    if isinstance(value, (int, float)):
        return [str(value)]
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        text = _to_text(item)
        if text:
            result.append(text)
    return result


def _to_dict_list(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _to_priority(value: Any) -> Priority:
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"high", "critical", "urgent", "must", "p0", "p1"}:
            return "high"
        if lowered in {"low", "minor", "nice to have", "p3"}:
            return "low"
        if lowered in {"medium", "normal", "moderate", "p2"}:
            return "medium"
    return "medium"


def _to_status_label(value: Any) -> str:
    if isinstance(value, str):
        lowered = value.strip().lower().replace("-", "_").replace(" ", "_")
        if lowered in {"completed", "complete", "done", "finished"}:
            return "completed"
        if lowered in {"in_progress", "started", "ongoing", "doing", "active"}:
            return "in_progress"
        if lowered in {"not_started", "todo", "pending", "not_started_yet", "open"}:
            return "not_started"
    return "not_started"


def _to_checklist_source(value: Any) -> str:
    if isinstance(value, str):
        lowered = value.strip().lower().replace("-", "_").replace(" ", "_")
        if lowered in {"confirmed", "explicit", "stated", "requirement"}:
            return "confirmed"
        if lowered in {"suggested", "assumption", "recommended", "inferred"}:
            return "suggested"
        if lowered in {
            "to_be_confirmed",
            "unclear",
            "missing",
            "optional",
            "unconfirmed",
            "tbc",
        }:
            return "to_be_confirmed"
    return "to_be_confirmed"


def _to_deliverable_classification(value: Any) -> str:
    if isinstance(value, str):
        lowered = value.strip().lower().replace("-", "_").replace(" ", "_")
        if lowered in {"confirmed", "explicit", "stated"}:
            return "confirmed"
        if lowered in {"to_be_confirmed", "tbc", "unclear", "missing", "optional", "unconfirmed"}:
            return "to_be_confirmed"
    return "to_be_confirmed"


TextStr = Annotated[str, BeforeValidator(_to_text)]
StrList = Annotated[list[str], BeforeValidator(_to_str_list)]
PriorityField = Annotated[Priority, BeforeValidator(_to_priority)]


class RawModel(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class RawConfirmed(RawModel):
    title: TextStr = Field(
        default="", validation_alias=AliasChoices("title", "name", "requirement", "item")
    )
    description: TextStr = Field(
        default="", validation_alias=AliasChoices("description", "detail", "summary")
    )
    source_quote: TextStr = Field(
        default="",
        validation_alias=AliasChoices(
            "source_quote", "source_quotation", "quote", "evidence", "exact_quote"
        ),
    )
    category: TextStr = Field(default="general", validation_alias=AliasChoices("category", "type"))


class RawUnclear(RawModel):
    title: TextStr = Field(
        default="", validation_alias=AliasChoices("title", "name", "requirement", "item")
    )
    description: TextStr = Field(
        default="", validation_alias=AliasChoices("description", "detail", "summary")
    )
    reason: TextStr = Field(
        default="",
        validation_alias=AliasChoices("reason", "ambiguity_reason", "why_unclear", "explanation"),
    )
    source_quote: TextStr = Field(
        default="",
        validation_alias=AliasChoices(
            "source_quote", "source_quotation", "quote", "evidence", "exact_quote"
        ),
    )
    suggested_question: TextStr = Field(
        default="",
        validation_alias=AliasChoices("suggested_question", "suggested_clarification", "question"),
    )
    category: TextStr = Field(default="general", validation_alias=AliasChoices("category", "type"))


class RawMissing(RawModel):
    title: TextStr = Field(
        default="", validation_alias=AliasChoices("title", "name", "missing_information", "item")
    )
    reason: TextStr = Field(
        default="", validation_alias=AliasChoices("reason", "explanation", "description")
    )
    impact: TextStr = Field(
        default="", validation_alias=AliasChoices("impact", "why_it_matters", "why_matters")
    )
    priority: PriorityField = "medium"
    suggested_question: TextStr = Field(
        default="", validation_alias=AliasChoices("suggested_question", "question")
    )
    category: TextStr = Field(default="general", validation_alias=AliasChoices("category", "type"))


class RawVaguePhrase(RawModel):
    phrase: TextStr = Field(default="", validation_alias=AliasChoices("phrase", "original_phrase"))
    explanation: TextStr = Field(
        default="", validation_alias=AliasChoices("explanation", "why_vague", "reason")
    )
    needs_clarification: TextStr = Field(
        default="",
        validation_alias=AliasChoices(
            "needs_clarification", "what_needs_clarification", "clarification_needed"
        ),
    )
    suggested_question: TextStr = Field(
        default="", validation_alias=AliasChoices("suggested_question", "question")
    )
    related_requirement: TextStr = Field(
        default="",
        validation_alias=AliasChoices("related_requirement", "related_finding", "requirement"),
    )


class RawContradiction(RawModel):
    title: TextStr = Field(
        default="", validation_alias=AliasChoices("title", "name", "description")
    )
    statements: StrList = Field(
        default_factory=list, validation_alias=AliasChoices("statements", "statements_list")
    )
    explanation: TextStr = Field(
        default="", validation_alias=AliasChoices("explanation", "reason", "description")
    )
    impact: TextStr = Field(default="", validation_alias=AliasChoices("impact", "why_it_matters"))
    suggested_question: TextStr = Field(
        default="", validation_alias=AliasChoices("suggested_question", "question")
    )
    priority: PriorityField = "high"


class RawDependency(RawModel):
    name: TextStr = Field(default="", validation_alias=AliasChoices("name", "title", "dependency"))
    why_needed: TextStr = Field(
        default="", validation_alias=AliasChoices("why_needed", "why", "reason", "description")
    )
    related_requirement: TextStr = Field(
        default="",
        validation_alias=AliasChoices("related_requirement", "related_finding", "requirement"),
    )
    suggested_owner: TextStr = Field(
        default="",
        validation_alias=AliasChoices(
            "suggested_owner", "suggested_responsible_party", "owner", "responsible_party"
        ),
    )
    status: TextStr = Field(
        default="suggested", validation_alias=AliasChoices("status", "classification")
    )
    source_quote: TextStr = Field(
        default="", validation_alias=AliasChoices("source_quote", "quote", "evidence")
    )


class RawDeliverable(RawModel):
    title: TextStr = Field(default="", validation_alias=AliasChoices("title", "name", "item"))
    description: TextStr = Field(
        default="", validation_alias=AliasChoices("description", "detail")
    )
    classification: TextStr = Field(
        default="confirmed", validation_alias=AliasChoices("classification", "status", "source")
    )
    related_finding_id: TextStr = Field(
        default="",
        validation_alias=AliasChoices("related_finding_id", "finding_id", "related_requirement_id"),
    )


class RawTimeline(RawModel):
    item: TextStr = Field(
        default="",
        validation_alias=AliasChoices("item", "milestone", "title", "name", "description"),
    )
    date: TextStr = Field(default="", validation_alias=AliasChoices("date", "deadline", "when"))
    status: TextStr = Field(
        default="", validation_alias=AliasChoices("status", "classification")
    )
    source_quote: TextStr = Field(
        default="", validation_alias=AliasChoices("source_quote", "quote", "evidence")
    )


class RawResponsibility(RawModel):
    party: TextStr = Field(default="client", validation_alias=AliasChoices("party", "owner", "who"))
    responsibility: TextStr = Field(
        default="",
        validation_alias=AliasChoices("responsibility", "description", "item", "title"),
    )
    status: TextStr = Field(
        default="suggested", validation_alias=AliasChoices("status", "classification")
    )
    source_quote: TextStr = Field(
        default="", validation_alias=AliasChoices("source_quote", "quote", "evidence")
    )


class RawAssumption(RawModel):
    description: TextStr = Field(
        default="",
        validation_alias=AliasChoices("description", "text", "assumption", "item"),
    )


class RawAcceptanceCriterion(RawModel):
    criterion: TextStr = Field(
        default="",
        validation_alias=AliasChoices("criterion", "text", "description", "item"),
    )


class RawChecklistItem(RawModel):
    task: TextStr = Field(default="", validation_alias=AliasChoices("task", "title", "name"))
    description: TextStr = Field(
        default="", validation_alias=AliasChoices("description", "detail")
    )
    status: Annotated[str, BeforeValidator(_to_status_label)] = "not_started"
    source_classification: Annotated[str, BeforeValidator(_to_checklist_source)] = (
        "to_be_confirmed"
    )
    related_finding_id: TextStr = Field(
        default="",
        validation_alias=AliasChoices("related_finding_id", "finding_id", "related_requirement_id"),
    )
    notes: TextStr = Field(default="", validation_alias=AliasChoices("notes", "note"))


class RawQuestion(RawModel):
    question: TextStr = Field(
        default="", validation_alias=AliasChoices("question", "text", "question_text")
    )
    reason: TextStr = Field(default="", validation_alias=AliasChoices("reason", "why", "purpose"))
    priority: PriorityField = "medium"
    related_requirement: TextStr = Field(
        default="",
        validation_alias=AliasChoices("related_requirement", "related_finding", "requirement"),
    )
    related_finding_id: TextStr = Field(
        default="",
        validation_alias=AliasChoices("related_finding_id", "finding_id"),
    )


RawModelList = Annotated[list[Any], BeforeValidator(_to_dict_list)]


class RawAnalysis(RawModel):
    project_title: TextStr = Field(
        default="", validation_alias=AliasChoices("project_title", "title")
    )
    project_overview: TextStr = Field(
        default="", validation_alias=AliasChoices("project_overview", "overview")
    )
    project_objective: TextStr = Field(
        default="", validation_alias=AliasChoices("project_objective", "objective")
    )
    confirmed: Annotated[list[RawConfirmed], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("confirmed", "confirmed_requirements"),
    )
    unclear: Annotated[list[RawUnclear], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("unclear", "unclear_requirements"),
    )
    missing: Annotated[list[RawMissing], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("missing", "missing_information"),
    )
    vague_phrases: Annotated[list[RawVaguePhrase], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("vague_phrases", "vague_language"),
    )
    potential_contradictions: Annotated[
        list[RawContradiction], BeforeValidator(_to_dict_list)
    ] = Field(
        default_factory=list,
        validation_alias=AliasChoices(
            "potential_contradictions", "contradictions", "potential_conflicts"
        ),
    )
    dependencies: Annotated[list[RawDependency], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("dependencies", "project_dependencies"),
    )
    deliverables: Annotated[list[RawDeliverable], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("deliverables", "project_deliverables"),
    )
    timeline: Annotated[list[RawTimeline], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("timeline", "milestones"),
    )
    responsibilities: Annotated[list[RawResponsibility], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("responsibilities", "client_responsibilities"),
    )
    assumptions: Annotated[list[RawAssumption], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("assumptions", "suggested_assumptions"),
    )
    acceptance_criteria: Annotated[
        list[RawAcceptanceCriterion], BeforeValidator(_to_dict_list)
    ] = Field(
        default_factory=list,
        validation_alias=AliasChoices("acceptance_criteria", "definition_of_done"),
    )
    checklist: Annotated[list[RawChecklistItem], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("checklist", "deliverables_checklist", "tasks"),
    )
    client_questions: Annotated[list[RawQuestion], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices(
            "client_questions", "questions", "clarification_questions"
        ),
    )


class RawBriefDeliverable(RawModel):
    title: TextStr = Field(default="", validation_alias=AliasChoices("title", "name"))
    description: TextStr = Field(default="", validation_alias=AliasChoices("description", "detail"))
    classification: TextStr = Field(
        default="confirmed", validation_alias=AliasChoices("status", "classification", "source")
    )


class RawBriefResponsibility(RawModel):
    responsibility: TextStr = Field(
        default="",
        validation_alias=AliasChoices("responsibility", "description", "item", "title"),
    )
    status: TextStr = Field(
        default="suggested", validation_alias=AliasChoices("status", "classification")
    )
    notes: TextStr = Field(default="", validation_alias=AliasChoices("notes", "note"))


class RawBrief(RawModel):
    project_title: TextStr = Field(
        default="", validation_alias=AliasChoices("project_title", "title")
    )
    project_overview: TextStr = Field(
        default="", validation_alias=AliasChoices("project_overview", "overview")
    )
    project_objective: TextStr = Field(
        default="", validation_alias=AliasChoices("project_objective", "objective")
    )
    confirmed_scope: StrList = Field(
        default_factory=list, validation_alias=AliasChoices("confirmed_scope", "confirmed_requirements")
    )
    unresolved_requirements: StrList = Field(
        default_factory=list,
        validation_alias=AliasChoices("unresolved_requirements", "unclear_requirements"),
    )
    missing_information: StrList = Field(
        default_factory=list, validation_alias=AliasChoices("missing_information", "missing")
    )
    deliverables: Annotated[list[RawBriefDeliverable], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list
    )
    timeline: StrList = Field(default_factory=list)
    client_responsibilities: Annotated[
        list[RawBriefResponsibility], BeforeValidator(_to_dict_list)
    ] = Field(
        default_factory=list, validation_alias=AliasChoices("client_responsibilities", "responsibilities")
    )
    assumptions_and_dependencies: StrList = Field(
        default_factory=list,
        validation_alias=AliasChoices("assumptions_and_dependencies", "assumptions", "dependencies"),
    )
    definition_of_done: StrList = Field(
        default_factory=list,
        validation_alias=AliasChoices("definition_of_done", "acceptance_criteria"),
    )
    checklist: Annotated[list[RawChecklistItem], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list
    )


class RawQuestions(RawModel):
    questions: Annotated[list[RawQuestion], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list,
        validation_alias=AliasChoices("questions", "client_questions", "clarification_questions"),
    )
    high: Annotated[list[RawQuestion], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list
    )
    medium: Annotated[list[RawQuestion], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list
    )
    low: Annotated[list[RawQuestion], BeforeValidator(_to_dict_list)] = Field(
        default_factory=list
    )

    def all_questions(self) -> list[RawQuestion]:
        grouped: list[RawQuestion] = []
        for priority, items in (
            ("high", self.high),
            ("medium", self.medium),
            ("low", self.low),
        ):
            for item in items:
                grouped.append(item.model_copy(update={"priority": priority}))
        return list(self.questions) + grouped
