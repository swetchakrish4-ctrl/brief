"""Pydantic models for clarification question generation."""

from __future__ import annotations

from typing import Optional

from pydantic import Field

from app.schemas.analysis import (
    AnalysisData,
    ClientQuestion,
    GenerationMeta,
    StrictModel,
)


class QuestionsRequest(StrictModel):
    analysis: AnalysisData
    instructions: Optional[str] = Field(default=None, max_length=2000)
    current_questions: Optional[list[ClientQuestion]] = None


class QuestionsResponse(StrictModel):
    high: list[ClientQuestion] = Field(default_factory=list)
    medium: list[ClientQuestion] = Field(default_factory=list)
    low: list[ClientQuestion] = Field(default_factory=list)
    total: int = 0
    meta: GenerationMeta
