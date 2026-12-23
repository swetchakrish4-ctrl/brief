"""FastAPI dependencies for settings and the AI provider."""

from __future__ import annotations

from fastapi import Request

from app.config import Settings
from app.services.ai_provider import AIProvider


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_ai_provider(request: Request) -> AIProvider:
    return request.app.state.ai_provider
