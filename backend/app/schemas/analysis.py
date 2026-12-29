"""Pydantic models for request validation and structured analysis output.

ID prefixes are stable so findings can be linked across the analysis:
C = confirmed, U = unclear, M = missing, V = vague phrase, X = contradiction,
D = dependency, DL = deliverable, T = timeline, R = responsibility,
A = assumption, AC = acceptance criterion, K = checklist item, Q = question.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

Priority = Literal["high", "medium", "low"]
EvidenceStatus = Literal["verified", "unverified", "none", "not_applicable"]
EngineType = Literal["ai", "development_fallback"]
GenerationEngine = Literal["ai", "development_fallback", "preserved"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


# ---------------------------------------------------------------------------
# Requests
# ---------------------------------------------------------------------------


class AnalyzeRequest(StrictModel):
    request_text: str = Field(
        ...,
        description="The original client request text. Validated against configured limits.",
    )
    client_name: str = Field("", max_length=80, description="Which thread sender is the client.")


# ---------------------------------------------------------------------------
# Findings
# ---------------------------------------------------------------------------


class ConfirmedFinding(StrictModel):
    id: str = ""
    title: str
    description: str
    source_quote: str
    category: str = "general"
    evidence_status: EvidenceStatus = "verified"


class UnclearFinding(StrictModel):
    id: str = ""
    title: str
    description: str
    reason: str
    source_quote: Optional[str] = None
    suggested_question: str = ""
    category: str = "general"
    evidence_status: EvidenceStatus = "verified"


class MissingFinding(StrictModel):
    id: str = ""
    title: str
    reason: str
    impact: str = ""
    priority: Priority = "medium"
    suggested_question: str = ""
    category: str = "general"
    evidence_status: Literal["not_applicable"] = "not_applicable"
    source_quote: Optional[str] = None


class VaguePhrase(StrictModel):
    id: str = ""
    phrase: str
    explanation: str
    needs_clarification: str
    suggested_question: str
    related_requirement: Optional[str] = None
    source: Literal["rule_based", "ai"] = "ai"


class ContradictionFinding(StrictModel):
    id: str = ""
    title: str
    statements: list[str] = Field(default_factory=list)
    explanation: str
    impact: str = ""
    suggested_question: str = ""
    priority: Priority = "high"


class DependencyItem(StrictModel):
    id: str = ""
    name: str
    why_needed: str
    related_requirement: Optional[str] = None
    suggested_owner: Optional[str] = None
    status: Literal["explicitly_stated", "suggested"] = "suggested"
    source_quote: Optional[str] = None


class DeliverableItem(StrictModel):
    id: str = ""
    title: str
    description: str = ""
    classification: Literal["confirmed", "to_be_confirmed"] = "confirmed"
    related_finding_id: Optional[str] = None


class TimelineItem(StrictModel):
    id: str = ""
    item: str
    date: Optional[str] = None
    status: Literal["confirmed", "to_be_confirmed"] = "to_be_confirmed"
    source_quote: Optional[str] = None


class ResponsibilityItem(StrictModel):
    id: str = ""
    party: Literal["client", "developer", "shared", "other"] = "client"
    responsibility: str
    status: Literal["confirmed", "suggested"] = "suggested"
    source_quote: Optional[str] = None


class AssumptionItem(StrictModel):
    id: str = ""
    description: str
    status: Literal["suggested"] = "suggested"


class AcceptanceCriterion(StrictModel):
    id: str = ""
    criterion: str


ChecklistStatus = Literal["not_started", "in_progress", "completed"]
ChecklistSource = Literal["confirmed", "to_be_confirmed", "suggested"]

_STATUS_VALUES: dict[str, str] = {
    "not_started": "not_started",
    "not_started_yet": "not_started",
    "todo": "not_started",
    "pending": "not_started",
    "open": "not_started",
    "in_progress": "in_progress",
    "started": "in_progress",
    "ongoing": "in_progress",
    "done": "completed",
    "complete": "completed",
    "completed": "completed",
}
_SOURCE_VALUES: dict[str, str] = {
    "confirmed": "confirmed",
    "explicit": "confirmed",
    "stated": "confirmed",
    "suggested": "suggested",
    "assumption": "suggested",
    "recommended": "suggested",
    "to_be_confirmed": "to_be_confirmed",
    "unclear": "to_be_confirmed",
    "missing": "to_be_confirmed",
    "optional": "to_be_confirmed",
    "unconfirmed": "to_be_confirmed",
    "tbc": "to_be_confirmed",
}


def _coerce_checklist_status(value: Any) -> Any:
    if isinstance(value, str):
        key = value.strip().lower().replace("-", "_").replace(" ", "_")
        return _STATUS_VALUES.get(key, value)
    return value


def _coerce_checklist_source(value: Any) -> Any:
    if isinstance(value, str):
        key = value.strip().lower().replace("-", "_").replace(" ", "_")
        return _SOURCE_VALUES.get(key, value)
    return value


ChecklistStatusField = Annotated[ChecklistStatus, BeforeValidator(_coerce_checklist_status)]
ChecklistSourceField = Annotated[ChecklistSource, BeforeValidator(_coerce_checklist_source)]


class ChecklistItem(StrictModel):
    id: str = ""
    task: str
    description: str = ""
    status: ChecklistStatusField = "not_started"
    source_classification: ChecklistSourceField = "confirmed"
    related_finding_id: Optional[str] = None
    notes: Optional[str] = None


class ClientQuestion(StrictModel):
    id: str = ""
    question: str
    reason: str = ""
    priority: Priority = "medium"
    related_requirement: Optional[str] = None
    related_finding_id: Optional[str] = None


# ---------------------------------------------------------------------------
# Analysis payload / response
# ---------------------------------------------------------------------------


class AnalysisData(StrictModel):
    """Analysis content. Used both as the AI/fallback draft and as client input."""

    project_title: str = ""
    project_overview: str = ""
    project_objective: str = ""
    confirmed: list[ConfirmedFinding] = Field(default_factory=list)
    unclear: list[UnclearFinding] = Field(default_factory=list)
    missing: list[MissingFinding] = Field(default_factory=list)
    vague_phrases: list[VaguePhrase] = Field(default_factory=list)
    potential_contradictions: list[ContradictionFinding] = Field(default_factory=list)
    dependencies: list[DependencyItem] = Field(default_factory=list)
    deliverables: list[DeliverableItem] = Field(default_factory=list)
    timeline: list[TimelineItem] = Field(default_factory=list)
    responsibilities: list[ResponsibilityItem] = Field(default_factory=list)
    assumptions: list[AssumptionItem] = Field(default_factory=list)
    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list)
    checklist: list[ChecklistItem] = Field(default_factory=list)
    client_questions: list[ClientQuestion] = Field(default_factory=list)
    removed_requirements: list[str] = Field(default_factory=list)


class AnalysisSummary(StrictModel):
    total_confirmed: int
    total_unclear: int
    total_missing: int
    total_questions: int
    total_vague_phrases: int
    total_contradictions: int
    total_dependencies: int
    total_checklist_items: int
    needs_clarification: bool


class AnalysisMeta(StrictModel):
    provider: str
    model: str
    engine: EngineType
    is_ai_generated: bool
    fallback_notice: Optional[str] = None
    analysed_at: datetime
    evidence_quotes_verified: int = 0
    evidence_quotes_rejected: int = 0
    warnings: list[str] = Field(default_factory=list)


class AnalysisResponse(AnalysisData):
    summary: AnalysisSummary
    meta: AnalysisMeta


class GenerationMeta(StrictModel):
    provider: str
    model: str
    engine: GenerationEngine
    is_ai_generated: bool
    fallback_notice: Optional[str] = None
    generated_at: datetime
