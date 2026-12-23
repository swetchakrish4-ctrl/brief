"""Pydantic models for health and info endpoints."""

from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.analysis import StrictModel


class HealthResponse(StrictModel):
    status: str = "ok"
    service: str
    version: str
    environment: str
    ai_provider: str
    ai_model: str
    ai_configured: bool
    dev_fallback_enabled: bool
    server_time: datetime
    endpoints: list[str] = Field(default_factory=list)
