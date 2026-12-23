"""Tests for POST /api/generate-brief and POST /api/generate-questions."""

from __future__ import annotations

from app.schemas.brief import SUGGESTED_ACCEPTANCE_NOTE
from app.services.ai_provider import (
    AIProviderRateLimitError,
    AIProviderUnavailableError,
    AIResponseParseError,
)
from tests.conftest import FakeProvider, make_client, make_settings

VAGUE_REQUEST = "I want a modern website for my business. Make it attractive and fast. I need it ASAP."
DETAILED_REQUEST = (
    "Build a three-page portfolio website with Home, About and Contact pages. Use React. "
    "The deadline is January 15, 2027. The client will provide the logo and content."
)


def clinic_analysis() -> dict:
    return {
        "project_title": "Clinic Booking Site",
        "project_overview": "A clinic website with online booking.",
        "project_objective": "Let patients book appointments online.",
        "confirmed": [
            {
                "id": "C001",
                "title": "Online booking",
                "description": "The client requested online booking.",
                "source_quote": "online booking",
                "category": "feature",
                "evidence_status": "verified",
            }
        ],
        "unclear": [
            {
                "id": "U001",
                "title": "Visual design",
                "description": "The client wants a modern look.",
                "reason": "Subjective wording.",
                "source_quote": "modern",
                "suggested_question": "Which design style do you prefer?",
                "category": "design",
                "evidence_status": "verified",
            }
        ],
        "missing": [
            {
                "id": "M001",
                "title": "Payment provider",
                "reason": "Not specified.",
                "impact": "Blocks payment work.",
                "priority": "high",
                "suggested_question": "Which payment provider should we use?",
                "category": "integrations",
                "evidence_status": "not_applicable",
                "source_quote": None,
            },
            {
                "id": "M002",
                "title": "Budget range",
                "reason": "No budget stated.",
                "impact": "Scope cannot be matched.",
                "priority": "medium",
                "suggested_question": "What budget range do you have?",
                "category": "budget",
                "evidence_status": "not_applicable",
                "source_quote": None,
            },
        ],
        "vague_phrases": [],
        "potential_contradictions": [],
        "dependencies": [
            {
                "id": "D001",
                "name": "Payment provider account",
                "why_needed": "Needed to accept payments.",
                "related_requirement": "Payment provider",
                "suggested_owner": "Client",
                "status": "suggested",
                "source_quote": None,
            }
        ],
        "deliverables": [],
        "timeline": [],
        "responsibilities": [],
        "assumptions": [],
        "acceptance_criteria": [],
        "checklist": [],
        "client_questions": [],
    }


def raw_brief_payload() -> dict:
    return {
        "project_title": "Clinic Booking Site",
        "project_overview": "A website for a clinic with online booking.",
        "project_objective": "Let patients book appointments online.",
        "confirmed_scope": ["Online booking"],
        "unresolved_requirements": ["Visual design"],
        "missing_information": ["Payment provider", "Budget range"],
        "deliverables": [
            {
                "title": "Booking website",
                "description": "Website with online booking.",
                "classification": "confirmed",
            },
            {
                "title": "Payment integration",
                "description": "Payment feature requested by the client.",
                "classification": "to_be_confirmed",
            },
        ],
        "timeline": ["Project launch: ASAP"],
        "client_responsibilities": [
            {"responsibility": "Provide clinic photos", "status": "Confirmed"},
            {"responsibility": "Share brand guidelines", "status": "Suggested"},
        ],
        "assumptions_and_dependencies": [
            "Suggested assumption: Content is provided by the clinic."
        ],
        "definition_of_done": [
            "Booking flow works.",
            "Client approves the final deliverables.",
        ],
        "checklist": [
            {
                "task": "Build booking flow",
                "description": "Implement the booking form and confirmation.",
                "status": "In Progress",
                "source_classification": "confirmed",
                "related_finding_id": "C001",
            },
            {
                "task": "Integrate the payment provider",
                "description": "Payment work.",
                "status": "not started",
                "source_classification": "confirmed",
                "related_finding_id": "M001",
            },
        ],
    }


def raw_questions_payload() -> dict:
    return {
        "questions": [
            {
                "question": "Which payment provider should we use?",
                "reason": "Payment work depends on it.",
                "priority": "HIGH",
                "related_requirement": "Payment provider",
                "related_finding_id": "M001",
            },
            {
                "question": "Which payment provider should we use",
                "reason": "Duplicate question.",
                "priority": "high",
                "related_finding_id": "M001",
            },
            {
                "question": "What budget range do you have?",
                "reason": "Budget is missing.",
                "priority": "medium",
                "related_finding_id": "M002",
            },
            {
                "question": "Which design style do you prefer?",
                "reason": "Design is vague.",
                "priority": "low",
                "related_finding_id": "U001",
            },
            {
                "question": "Any preferred launch date?",
                "reason": "No date given.",
                "priority": "low",
                "related_finding_id": "",
            },
        ]
    }


# ---------------------------------------------------------------------------
# Brief generation
# ---------------------------------------------------------------------------


def test_ai_brief_generation_normalizes_labels_and_timeline():
    provider = FakeProvider([raw_brief_payload()])
    client = make_client(provider=provider)
    response = client.post("/api/generate-brief", json={"analysis": clinic_analysis()})
    assert response.status_code == 200, response.text
    body = response.json()

    assert body["meta"]["engine"] == "ai"
    assert body["meta"]["provider"] == "fake-provider"
    assert body["meta"]["model"] == "fake-model"
    assert body["meta"]["is_ai_generated"] is True
    assert body["meta"]["fallback_notice"] is None
    assert len(provider.calls) == 1
    assert "project brief" in provider.calls[0]["system"].lower()
    assert "Clinic Booking Site" in provider.calls[0]["user"]
    assert "Payment provider" in provider.calls[0]["user"]

    assert body["project_title"] == "Clinic Booking Site"
    assert body["project_overview"].startswith("A website for a clinic")
    assert body["project_objective"].startswith("Let patients")
    assert body["confirmed_scope"] == ["Online booking"]
    assert body["unresolved_requirements"] == ["Visual design"]
    assert body["missing_information"] == ["Payment provider", "Budget range"]

    deliverables = {item["title"]: item for item in body["deliverables"]}
    assert deliverables["Booking website"]["status"] == "Confirmed"
    payment = deliverables["Payment integration"]
    assert payment["status"] == "To be confirmed"
    assert payment["description"].lower().startswith("to be confirmed")

    assert body["timeline"] == ["Exact project deadline: To be confirmed."]

    responsibilities = {item["responsibility"]: item for item in body["client_responsibilities"]}
    assert responsibilities["Provide clinic photos"]["status"] == "Confirmed"
    assert responsibilities["Share brand guidelines"]["status"] == "Suggested"

    assert body["definition_of_done"] == [
        "Booking flow works.",
        "Client approves the final deliverables.",
    ]
    assert body["definition_of_done_note"] == SUGGESTED_ACCEPTANCE_NOTE

    checklist = {item["task"]: item for item in body["checklist"]}
    assert checklist["Build booking flow"]["status"] == "in_progress"
    assert checklist["Build booking flow"]["source_classification"] == "confirmed"
    # Linked to a missing finding, so it cannot stay "confirmed".
    assert checklist["Integrate the payment provider"]["source_classification"] == "to_be_confirmed"
    # Confirmation tasks derived for unresolved findings without a linked task.
    assert "Confirm visual design" in checklist
    assert "Confirm budget range" in checklist
    assert checklist["Confirm visual design"]["source_classification"] == "to_be_confirmed"


def test_ai_brief_empty_sections_are_filled_from_analysis():
    provider = FakeProvider([{"project_title": "Clinic Site"}])
    client = make_client(provider=provider)
    response = client.post("/api/generate-brief", json={"analysis": clinic_analysis()})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["project_title"] == "Clinic Site"
    assert body["project_overview"] == "A clinic website with online booking."
    assert body["project_objective"] == "Let patients book appointments online."
    assert body["confirmed_scope"]
    assert body["unresolved_requirements"]
    assert body["missing_information"]
    assert body["deliverables"]
    assert body["timeline"] == ["Exact project deadline: To be confirmed."]
    assert body["client_responsibilities"]
    assert all(
        item["status"] == "Suggested" for item in body["client_responsibilities"]
    )
    assert body["assumptions_and_dependencies"]
    assert body["definition_of_done"]
    assert body["checklist"]
    assert body["definition_of_done_note"] == SUGGESTED_ACCEPTANCE_NOTE


def test_brief_edits_are_preserved_without_ai_call_when_no_instructions():
    provider = FakeProvider([])
    client = make_client(provider=provider)
    current_brief = {
        "project_title": "My Edited Title",
        "project_overview": "Edited overview",
        "project_objective": "Edited objective",
        "confirmed_scope": ["Edited scope"],
        "unresolved_requirements": [],
        "missing_information": [],
        "deliverables": [
            {"title": "Custom deliverable", "description": "My notes", "status": "To be confirmed"}
        ],
        "timeline": ["My timeline"],
        "client_responsibilities": [{"responsibility": "My responsibility", "status": "Confirmed"}],
        "assumptions_and_dependencies": [],
        "definition_of_done": ["My criterion"],
        "checklist": [
            {
                "task": "My task",
                "description": "My description",
                "status": "Completed",
                "source_classification": "confirmed",
            }
        ],
    }
    response = client.post(
        "/api/generate-brief",
        json={"analysis": clinic_analysis(), "current_brief": current_brief},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert provider.calls == []
    assert body["meta"]["engine"] == "preserved"
    assert body["meta"]["provider"] == "user-preserved"
    assert body["meta"]["is_ai_generated"] is False
    assert body["project_title"] == "My Edited Title"
    assert body["confirmed_scope"] == ["Edited scope"]
    assert body["unresolved_requirements"] == []
    assert body["missing_information"] == []
    assert body["deliverables"][0]["title"] == "Custom deliverable"
    assert body["deliverables"][0]["status"] == "To be confirmed"
    assert body["deliverables"][0]["description"].lower().startswith("to be confirmed")
    assert body["timeline"] == ["My timeline"]
    assert body["client_responsibilities"] == [
        {"responsibility": "My responsibility", "status": "Confirmed", "notes": None}
    ]
    assert body["definition_of_done"] == ["My criterion"]
    assert len(body["checklist"]) == 1
    assert body["checklist"][0]["task"] == "My task"
    assert body["checklist"][0]["status"] == "completed"


def test_brief_refinement_with_instructions_calls_ai_with_current_brief():
    raw = raw_brief_payload()
    raw["project_title"] = "Refined Title"
    provider = FakeProvider([raw])
    client = make_client(provider=provider)
    response = client.post(
        "/api/generate-brief",
        json={
            "analysis": clinic_analysis(),
            "instructions": "Use a more formal tone.",
            "current_brief": {"project_title": "Old Title", "confirmed_scope": ["Old scope"]},
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["project_title"] == "Refined Title"
    assert body["meta"]["engine"] == "ai"
    assert len(provider.calls) == 1
    assert "Use a more formal tone." in provider.calls[0]["user"]
    assert "Old Title" in provider.calls[0]["user"]


def test_brief_fallback_is_labelled_and_derived_from_analysis(fallback_client):
    analysis_response = fallback_client.post(
        "/api/analyze", json={"request_text": DETAILED_REQUEST}
    )
    assert analysis_response.status_code == 200
    analysis = analysis_response.json()

    response = fallback_client.post("/api/generate-brief", json={"analysis": analysis})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["meta"]["engine"] == "development_fallback"
    assert body["meta"]["is_ai_generated"] is False
    assert "not AI analysis" in body["meta"]["fallback_notice"]
    assert body["definition_of_done_note"] == SUGGESTED_ACCEPTANCE_NOTE
    assert body["project_title"] == "Portfolio Website"
    assert any("January 15, 2027" in line for line in body["timeline"])
    responsibilities = {item["responsibility"]: item["status"] for item in body["client_responsibilities"]}
    assert responsibilities["Provide the logo"] == "Confirmed"
    assert responsibilities["Provide the content"] == "Confirmed"
    assert "Home, About and Contact pages are implemented." in body["definition_of_done"]
    assert "The project is built with React." in body["definition_of_done"]
    assert "Client approves the final deliverables." in body["definition_of_done"]
    assert all(item["status"] in {"Confirmed", "To be confirmed"} for item in body["deliverables"])
    assert any("Budget" in line for line in body["missing_information"])
    assert body["checklist"]


def test_brief_fallback_asap_shows_deadline_to_be_confirmed(fallback_client):
    analysis = fallback_client.post("/api/analyze", json={"request_text": VAGUE_REQUEST}).json()
    response = fallback_client.post("/api/generate-brief", json={"analysis": analysis})
    assert response.status_code == 200
    body = response.json()
    assert body["timeline"] == ["Exact project deadline: To be confirmed."]
    assert any(item["responsibility"] for item in body["client_responsibilities"])
    assert body["meta"]["fallback_notice"]


def test_brief_unconfigured_without_fallback_returns_503():
    client = make_client(make_settings(ai_allow_dev_fallback=False))
    response = client.post("/api/generate-brief", json={"analysis": clinic_analysis()})
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "ai_not_configured"


def test_brief_ai_provider_errors_are_friendly():
    cases = [
        (AIProviderRateLimitError(), 429, "ai_rate_limited"),
        (AIProviderUnavailableError(), 502, "ai_unavailable"),
        (AIResponseParseError(), 502, "ai_invalid_response"),
    ]
    for error, status, code in cases:
        provider = FakeProvider([error])
        client = make_client(provider=provider)
        response = client.post("/api/generate-brief", json={"analysis": clinic_analysis()})
        assert response.status_code == status
        assert response.json()["detail"]["code"] == code
        assert "project_title" not in response.json()


def test_brief_request_validation():
    client = make_client()
    missing = client.post("/api/generate-brief", json={})
    assert missing.status_code == 422
    assert missing.json()["detail"]["code"] == "validation_error"
    long_instructions = client.post(
        "/api/generate-brief",
        json={"analysis": clinic_analysis(), "instructions": "x" * 2001},
    )
    assert long_instructions.status_code == 422


# ---------------------------------------------------------------------------
# Question generation
# ---------------------------------------------------------------------------


def test_ai_questions_are_deduplicated_sorted_and_grouped():
    provider = FakeProvider([raw_questions_payload()])
    client = make_client(provider=provider)
    response = client.post(
        "/api/generate-questions", json={"analysis": clinic_analysis()}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["meta"]["engine"] == "ai"
    assert body["meta"]["is_ai_generated"] is True
    assert len(provider.calls) == 1
    assert "questions" in provider.calls[0]["user"].lower()

    assert body["total"] == 4
    assert len(body["high"]) == 1
    assert len(body["medium"]) == 1
    assert len(body["low"]) == 2
    assert body["high"][0]["question"] == "Which payment provider should we use?"
    assert body["high"][0]["priority"] == "high"
    assert body["high"][0]["id"] == "Q001"
    assert body["medium"][0]["id"] == "Q002"
    assert body["low"][0]["id"] == "Q003"
    assert body["low"][1]["id"] == "Q004"
    for group in ("high", "medium", "low"):
        for item in body[group]:
            assert item["reason"]
            assert item["related_requirement"] or item["question"]


def test_ai_questions_add_derived_questions_for_unlinked_findings():
    provider = FakeProvider([{"questions": [{"question": "Which payment provider do you prefer?", "reason": "Payment.", "priority": "high", "related_finding_id": "M001"}]}])
    client = make_client(provider=provider)
    body = client.post("/api/generate-questions", json={"analysis": clinic_analysis()}).json()
    questions = body["high"] + body["medium"] + body["low"]
    texts = [item["question"].lower() for item in questions]
    assert any("payment provider" in text for text in texts)
    assert any("design" in text for text in texts)
    assert any("budget" in text for text in texts)
    assert body["total"] == 3
    assert len(body["high"]) == 1
    assert len(body["medium"]) == 2


def test_questions_edits_are_preserved_without_ai_call_when_no_instructions():
    provider = FakeProvider([])
    client = make_client(provider=provider)
    current = [
        {"question": "Low priority question?", "reason": "Nice to know.", "priority": "low"},
        {"question": "High priority question?", "reason": "Blocks scope.", "priority": "high"},
        {"question": "Medium priority question?", "reason": "Helps planning.", "priority": "medium"},
    ]
    response = client.post(
        "/api/generate-questions",
        json={"analysis": clinic_analysis(), "current_questions": current},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert provider.calls == []
    assert body["meta"]["engine"] == "preserved"
    assert body["total"] == 3
    assert [item["question"] for item in body["high"]] == ["High priority question?"]
    assert [item["question"] for item in body["medium"]] == ["Medium priority question?"]
    assert [item["question"] for item in body["low"]] == ["Low priority question?"]
    assert [item["id"] for item in body["high"] + body["medium"] + body["low"]] == [
        "Q001",
        "Q002",
        "Q003",
    ]


def test_questions_refinement_with_instructions_calls_ai():
    provider = FakeProvider([raw_questions_payload()])
    client = make_client(provider=provider)
    response = client.post(
        "/api/generate-questions",
        json={
            "analysis": clinic_analysis(),
            "instructions": "Keep the tone short.",
            "current_questions": [
                {"question": "Old question?", "reason": "Old.", "priority": "low"}
            ],
        },
    )
    assert response.status_code == 200
    assert len(provider.calls) == 1
    assert "Keep the tone short." in provider.calls[0]["user"]
    assert "Old question?" in provider.calls[0]["user"]


def test_questions_fallback_groups_derived_questions(fallback_client):
    analysis = fallback_client.post("/api/analyze", json={"request_text": VAGUE_REQUEST}).json()
    response = fallback_client.post(
        "/api/generate-questions", json={"analysis": analysis}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["meta"]["engine"] == "development_fallback"
    assert body["meta"]["is_ai_generated"] is False
    assert body["meta"]["fallback_notice"]
    assert body["total"] == len(body["high"]) + len(body["medium"]) + len(body["low"])
    assert body["total"] > 0
    assert any("launch date" in q["question"].lower() or "asap" in q["question"].lower() for q in body["high"])
    assert any("design" in q["question"].lower() or "websites" in q["question"].lower() for q in body["medium"])
    for group in ("high", "medium", "low"):
        for item in body[group]:
            assert item["reason"]
            assert item["related_requirement"]
            assert item["priority"] == group


def test_questions_fallback_without_precomputed_questions(fallback_client):
    analysis = fallback_client.post("/api/analyze", json={"request_text": VAGUE_REQUEST}).json()
    analysis["client_questions"] = []
    response = fallback_client.post(
        "/api/generate-questions", json={"analysis": analysis}
    )
    assert response.status_code == 200
    body = response.json()
    derived_from_unclear = [q for q in body["high"] + body["medium"] + body["low"]]
    assert derived_from_unclear
    assert any("budget" in q["question"].lower() for q in body["medium"])


def test_questions_unconfigured_without_fallback_returns_503():
    client = make_client(make_settings(ai_allow_dev_fallback=False))
    response = client.post("/api/generate-questions", json={"analysis": clinic_analysis()})
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "ai_not_configured"


def test_questions_ai_provider_error_is_friendly():
    provider = FakeProvider([AIProviderUnavailableError()])
    client = make_client(provider=provider)
    response = client.post("/api/generate-questions", json={"analysis": clinic_analysis()})
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "ai_unavailable"
    assert "high" not in response.json()
