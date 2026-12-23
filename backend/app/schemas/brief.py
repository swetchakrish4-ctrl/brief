"""Pydantic models for structured project brief generation."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field

from app.schemas.analysis import (
    AnalysisData,
    ChecklistItem,
    GenerationMeta,
    StrictModel,
)

SUGGESTED_ACCEPTANCE_NOTE = "Suggested acceptance criteria — client approval required."


class BriefDeliverable(StrictModel):
    title: str
    description: str = ""
    status: Literal["Confirmed", "To be confirmed"] = "Confirmed"


class BriefResponsibility(StrictModel):
    responsibility: str
    status: Literal["Confirmed", "Suggested"] = "Suggested"
    notes: Optional[str] = None


class BriefDraft(StrictModel):
    project_title: str = ""
    project_overview: str = ""
    project_objective: str = ""
    confirmed_scope: list[str] = Field(default_factory=list)
    unresolved_requirements: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    deliverables: list[BriefDeliverable] = Field(default_factory=list)
    timeline: list[str] = Field(default_factory=list)
    client_responsibilities: list[BriefResponsibility] = Field(default_factory=list)
    assumptions_and_dependencies: list[str] = Field(default_factory=list)
    definition_of_done: list[str] = Field(default_factory=list)
    checklist: list[ChecklistItem] = Field(default_factory=list)


class BriefRequest(StrictModel):
    analysis: AnalysisData
    instructions: Optional[str] = Field(default=None, max_length=2000)
    current_brief: Optional[BriefDraft] = None


class BriefResponse(BriefDraft):
    definition_of_done_note: str = SUGGESTED_ACCEPTANCE_NOTE
    meta: GenerationMeta
