"""API endpoints for BriefReady."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.api.deps import get_ai_provider, get_app_settings
from app.config import Settings
from app.schemas.analysis import AnalysisResponse, AnalyzeRequest
from app.schemas.brief import BriefRequest, BriefResponse
from app.schemas.health import HealthResponse
from app.schemas.questions import QuestionsRequest, QuestionsResponse
from app.services import analysis_service
from app.services.ai_provider import AIProvider
from app.services.thread import only_client

router = APIRouter(prefix="/api", tags=["briefready"])


@router.get("/health", response_model=HealthResponse)
async def health(
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    """Report backend availability and provider configuration (never secrets)."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        ai_provider=settings.ai_provider,
        ai_model=settings.resolved_model,
        ai_configured=settings.provider_configured,
        dev_fallback_enabled=settings.ai_allow_dev_fallback,
        server_time=datetime.now(timezone.utc),
        endpoints=[
            "GET /api/health",
            "POST /api/analyze",
            "POST /api/generate-brief",
            "POST /api/generate-questions",
        ],
    )


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(
    payload: AnalyzeRequest,
    settings: Settings = Depends(get_app_settings),
    provider: AIProvider = Depends(get_ai_provider),
) -> AnalysisResponse:
    """Analyse the original client request and return a validated structured analysis."""
    result = await analysis_service.analyze_request(
        payload.request_text, settings=settings, provider=provider
    )
    return only_client(result, payload.request_text, payload.client_name.strip())


@router.post("/generate-brief", response_model=BriefResponse)
async def generate_brief(
    payload: BriefRequest,
    settings: Settings = Depends(get_app_settings),
    provider: AIProvider = Depends(get_ai_provider),
) -> BriefResponse:
    """Generate or refine a structured project brief from validated analysis data."""
    return await analysis_service.generate_brief(
        payload, settings=settings, provider=provider
    )


@router.post("/generate-questions", response_model=QuestionsResponse)
async def generate_questions(
    payload: QuestionsRequest,
    settings: Settings = Depends(get_app_settings),
    provider: AIProvider = Depends(get_ai_provider),
) -> QuestionsResponse:
    """Generate or refine prioritised client clarification questions."""
    return await analysis_service.generate_questions(
        payload, settings=settings, provider=provider
    )
