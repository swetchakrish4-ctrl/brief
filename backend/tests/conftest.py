"""Shared pytest fixtures and helpers."""

from __future__ import annotations

import copy
from typing import Any, Optional

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_ai_provider
from app.config import Settings
from app.main import create_app
from app.services.ai_provider import AIProvider

SAMPLE_REQUEST = (
    "I want a modern website for my business. It needs a contact form. "
    "Make it attractive and fast. I need it ASAP. "
    "We would also like a blog with three posts. Make it feel trustworthy and calming."
)


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "_env_file": None,
        "app_env": "test",
        "ai_provider": "openai",
        "ai_api_key": "",
        "ai_model": "",
        "ai_base_url": "",
        "ai_timeout_seconds": 5.0,
        "ai_allow_dev_fallback": False,
        "cors_origins": "http://localhost:5173",
        "min_request_chars": 10,
        "max_request_chars": 10_000,
    }
    values.update(overrides)
    return Settings(**values)


class FakeProvider(AIProvider):
    """Test double that returns queued JSON objects or raises queued exceptions."""

    def __init__(
        self,
        responses: Optional[list[Any]] = None,
        *,
        name: str = "fake-provider",
        model: str = "fake-model",
    ):
        self.name = name
        self.model = model
        self.responses = list(responses or [])
        self.calls: list[dict[str, str]] = []

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        self.calls.append({"system": system_prompt, "user": user_prompt})
        if not self.responses:
            raise AssertionError("FakeProvider has no queued response")
        item = self.responses.pop(0)
        if isinstance(item, Exception):
            raise item
        if callable(item):
            return item(system_prompt, user_prompt)
        return copy.deepcopy(item)


def make_client(
    settings: Optional[Settings] = None,
    provider: Optional[AIProvider] = None,
    *,
    raise_server_exceptions: bool = True,
) -> TestClient:
    settings = settings or make_settings()
    app = create_app(settings)
    if provider is not None:
        app.dependency_overrides[get_ai_provider] = lambda: provider
    return TestClient(app, raise_server_exceptions=raise_server_exceptions)


def raw_analysis_payload() -> dict[str, Any]:
    """A representative AI analysis response for SAMPLE_REQUEST.

    It includes valid items, a fabricated confirmed quote, an invalid unclear
    quote, a missing item with a quote, duplicate vague phrases, an unverified
    timeline date and checklist items linked to unconfirmed findings.
    """
    return {
        "project_title": "Business Website",
        "project_overview": "The client wants a modern business website with a contact form.",
        "project_objective": "To be confirmed with the client.",
        "confirmed": [
            {
                "id": "C001",
                "title": "Business website",
                "description": "The client requested a modern website for the business.",
                "source_quote": "modern website",
                "category": "project_type",
            },
            {
                "id": "C002",
                "title": "Contact form",
                "description": "The client requested a contact form.",
                "source_quote": "contact form",
                "category": "feature",
            },
            {
                "id": "C003",
                "title": "Online booking",
                "description": "The client requested an online booking system.",
                "source_quote": "online booking system",
                "category": "feature",
            },
        ],
        "unclear": [
            {
                "id": "U001",
                "title": "Blog",
                "description": "The client mentioned a blog with three posts.",
                "source_quote": "a blog with three posts",
                "reason": "The client did not say whether the blog is required for launch.",
                "suggested_question": "Should the blog be included in the initial release?",
                "category": "feature",
            },
            {
                "id": "U002",
                "title": "Unverifiable item",
                "description": "This item has a quote that is not in the request.",
                "source_quote": "definitely not in the request",
                "reason": "Unclear requirement.",
                "suggested_question": "Could you clarify this item?",
                "category": "general",
            },
        ],
        "missing": [
            {
                "id": "M001",
                "title": "Exact launch date",
                "reason": "The client said ASAP but did not give a date.",
                "impact": "The timeline cannot be planned.",
                "priority": "high",
                "suggested_question": "What is the exact launch date?",
                "category": "timeline",
                "source_quote": "ASAP",
            },
            {
                "id": "M002",
                "title": "Budget range",
                "reason": "The client did not state a budget.",
                "impact": "Scope cannot be matched to a budget.",
                "priority": "medium",
                "suggested_question": "What budget range do you have in mind?",
                "category": "budget",
            },
        ],
        "vague_phrases": [
            {
                "id": "V001",
                "phrase": "modern",
                "explanation": "Subjective style word.",
                "needs_clarification": "Visual style.",
                "suggested_question": "Which style do you mean?",
                "related_requirement": "Visual design",
            },
            {
                "id": "V002",
                "phrase": "trustworthy and calming",
                "explanation": "The client used subjective feeling words without a visual direction.",
                "needs_clarification": "The colours, imagery and tone that create this feeling.",
                "suggested_question": "Which websites or brands create the trustworthy and calming feeling you want?",
                "related_requirement": "Visual design expectations",
            },
        ],
        "potential_contradictions": [
            {
                "id": "X001",
                "title": "Fast timeline vs. blog scope",
                "statements": ["I need it ASAP", "a blog with three posts"],
                "explanation": "The client wants the project ASAP while also adding a blog with three posts.",
                "impact": "The launch scope and timeline may conflict.",
                "suggested_question": "Should the blog be part of the first launch or a later phase?",
                "priority": "medium",
            }
        ],
        "dependencies": [
            {
                "id": "D001",
                "name": "Blog content",
                "why_needed": "The blog needs posts before it can be published.",
                "related_requirement": "Blog",
                "suggested_owner": "Client",
                "status": "explicitly_stated",
                "source_quote": "a blog with three posts",
            },
            {
                "id": "D002",
                "name": "Brand logo",
                "why_needed": "The logo is needed for the website header.",
                "related_requirement": "Business website",
                "suggested_owner": "Client",
                "status": "suggested",
                "source_quote": None,
            },
        ],
        "deliverables": [
            {
                "title": "Business website",
                "description": "The confirmed website.",
                "classification": "confirmed",
                "related_finding_id": "C001",
            },
            {
                "title": "Blog",
                "description": "Optional blog mentioned by the client.",
                "classification": "to_be_confirmed",
                "related_finding_id": "U001",
            },
            {
                "title": "Booking system",
                "description": "Booking flow.",
                "classification": "confirmed",
                "related_finding_id": "U002",
            },
        ],
        "timeline": [
            {
                "item": "Exact project deadline",
                "date": None,
                "status": "to_be_confirmed",
                "source_quote": "ASAP",
            },
            {
                "item": "Launch",
                "date": "February 1, 2027",
                "status": "confirmed",
                "source_quote": "launching on February 1, 2027",
            },
        ],
        "responsibilities": [
            {
                "party": "client",
                "responsibility": "Provide the logo",
                "status": "confirmed",
                "source_quote": "the client will provide the logo",
            },
            {
                "party": "developer",
                "responsibility": "Build the website",
                "status": "suggested",
            },
        ],
        "assumptions": [
            {"description": "The blog is optional until the client confirms it."}
        ],
        "acceptance_criteria": [],
        "checklist": [
            {
                "task": "Create the contact form",
                "description": "Build and test the contact form.",
                "status": "Done",
                "source_classification": "confirmed",
                "related_finding_id": "C002",
            },
            {
                "task": "Confirm blog scope",
                "description": "Ask whether the blog is in the first release.",
                "status": "In Progress",
                "source_classification": "confirmed",
                "related_finding_id": "U002",
            },
            {
                "task": "Confirm launch date",
                "description": "Get the exact launch date.",
                "status": "not started",
                "source_classification": "confirmed",
                "related_finding_id": "M001",
            },
        ],
        "client_questions": [
            {
                "question": "What is the launch date?",
                "reason": "The timeline is undefined.",
                "priority": "critical",
                "related_requirement": "Exact launch date",
                "related_finding_id": "M001",
            }
        ],
    }


@pytest.fixture
def fallback_settings() -> Settings:
    return make_settings(ai_provider="openai", ai_api_key="", ai_allow_dev_fallback=True)


@pytest.fixture
def fallback_client(fallback_settings: Settings):
    with make_client(fallback_settings) as client:
        yield client
