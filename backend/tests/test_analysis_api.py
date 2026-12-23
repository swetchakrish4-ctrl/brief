"""Tests for POST /api/analyze: AI flow, evidence validation and error handling."""

from __future__ import annotations

import pytest

from app.services.ai_provider import (
    AIProviderAuthError,
    AIProviderNotConfiguredError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    AIResponseParseError,
)
from tests.conftest import (
    SAMPLE_REQUEST,
    FakeProvider,
    make_client,
    make_settings,
    raw_analysis_payload,
)


def _analyze_with_fake():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)
    response = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert response.status_code == 200, response.text
    return response.json(), provider


def test_analysis_calls_provider_with_system_and_user_prompts():
    body, provider = _analyze_with_fake()
    assert len(provider.calls) == 1
    call = provider.calls[0]
    assert "ACCURACY" in call["system"]
    assert "TRACEABILITY" in call["system"]
    assert "source_quote" in call["system"]
    assert "missing" in call["system"].lower()
    assert SAMPLE_REQUEST in call["user"]
    assert body["meta"]["engine"] == "ai"
    assert body["meta"]["provider"] == "fake-provider"
    assert body["meta"]["model"] == "fake-model"
    assert body["meta"]["is_ai_generated"] is True
    assert body["meta"]["fallback_notice"] is None


def test_confirmed_findings_with_unverified_quote_are_downgraded():
    body, _ = _analyze_with_fake()
    confirmed_titles = [item["title"] for item in body["confirmed"]]
    assert confirmed_titles == ["Business website", "Contact form"]
    assert [item["id"] for item in body["confirmed"]] == ["C001", "C002"]
    assert all(item["evidence_status"] == "verified" for item in body["confirmed"])
    for item in body["confirmed"]:
        assert item["source_quote"].lower() in SAMPLE_REQUEST.lower()

    downgraded = [item for item in body["unclear"] if item["title"] == "Online booking"]
    assert len(downgraded) == 1
    assert downgraded[0]["source_quote"] is None
    assert downgraded[0]["evidence_status"] == "unverified"
    assert "not found in the original request" in downgraded[0]["reason"]
    assert downgraded[0]["suggested_question"].startswith("Could you confirm")


def test_unclear_finding_with_invalid_quote_has_quote_removed():
    body, _ = _analyze_with_fake()
    unverified = [item for item in body["unclear"] if item["title"] == "Unverifiable item"]
    assert len(unverified) == 1
    assert unverified[0]["source_quote"] is None
    assert unverified[0]["evidence_status"] == "unverified"
    verified = [item for item in body["unclear"] if item["title"] == "Blog"]
    assert verified[0]["evidence_status"] == "verified"
    assert verified[0]["source_quote"] == "a blog with three posts"


def test_missing_findings_have_no_quote_and_are_classified_correctly():
    body, _ = _analyze_with_fake()
    assert [item["id"] for item in body["missing"]] == ["M001", "M002"]
    for item in body["missing"]:
        assert item["source_quote"] is None
        assert item["evidence_status"] == "not_applicable"
        assert item["priority"] in {"high", "medium", "low"}
    launch = body["missing"][0]
    assert launch["title"] == "Exact launch date"
    assert launch["priority"] == "high"


def test_vague_phrases_merge_rule_based_and_ai_without_duplicates():
    body, _ = _analyze_with_fake()
    phrases = [item["phrase"].lower() for item in body["vague_phrases"]]
    assert phrases.count("modern") == 1
    for expected in ("modern", "attractive", "fast", "asap"):
        assert expected in phrases
    assert "trustworthy and calming" in phrases
    sources = {item["phrase"].lower(): item["source"] for item in body["vague_phrases"]}
    assert sources["modern"] == "rule_based"
    assert sources["trustworthy and calming"] == "ai"
    assert [item["id"] for item in body["vague_phrases"]] == [
        f"V{i:03d}" for i in range(1, len(body["vague_phrases"]) + 1)
    ]


def test_ai_contradiction_is_labelled_and_kept():
    body, _ = _analyze_with_fake()
    assert len(body["potential_contradictions"]) == 1
    item = body["potential_contradictions"][0]
    assert item["title"].startswith("Potential contradiction:")
    assert item["statements"] == ["I need it ASAP", "a blog with three posts"]
    assert item["explanation"]
    assert item["impact"]
    assert item["suggested_question"]
    assert item["priority"] == "medium"
    assert item["id"] == "X001"


def test_dependencies_keep_only_verified_explicit_statements():
    body, _ = _analyze_with_fake()
    deps = {item["name"]: item for item in body["dependencies"]}
    assert deps["Blog content"]["status"] == "explicitly_stated"
    assert deps["Blog content"]["source_quote"] == "a blog with three posts"
    assert deps["Brand logo"]["status"] == "suggested"
    assert deps["Brand logo"]["source_quote"] is None
    assert [item["id"] for item in body["dependencies"]] == ["D001", "D002"]


def test_deliverables_are_normalized_and_linked_to_unconfirmed_findings():
    body, _ = _analyze_with_fake()
    deliverables = body["deliverables"]
    assert [item["id"] for item in deliverables] == ["DL001", "DL002", "DL003"]
    by_title = {item["title"]: item for item in deliverables}
    assert by_title["Business website"]["classification"] == "confirmed"
    assert by_title["Blog"]["classification"] == "to_be_confirmed"
    booking = by_title["Booking system"]
    assert booking["classification"] == "to_be_confirmed"
    assert booking["description"].lower().startswith("to be confirmed")


def test_timeline_unverified_dates_are_downgraded_and_asap_is_to_be_confirmed():
    body, _ = _analyze_with_fake()
    timeline = body["timeline"]
    assert len(timeline) == 2
    for item in timeline:
        assert item["status"] == "to_be_confirmed"
        assert item["date"] is None
    asap_item = next(item for item in timeline if item["item"] == "Exact project deadline")
    assert asap_item["source_quote"] == "ASAP"


def test_responsibilities_downgrade_unverified_confirmed_items():
    body, _ = _analyze_with_fake()
    responsibilities = {item["responsibility"]: item for item in body["responsibilities"]}
    logo = responsibilities["Provide the logo"]
    assert logo["status"] == "suggested"
    assert logo["source_quote"] is None
    assert responsibilities["Build the website"]["party"] == "developer"
    assert all(item["status"] in {"confirmed", "suggested"} for item in body["responsibilities"])


def test_acceptance_criteria_are_derived_when_ai_returns_none():
    body, _ = _analyze_with_fake()
    criteria = [item["criterion"] for item in body["acceptance_criteria"]]
    assert "Required website pages are implemented." in criteria
    assert "Contact form is implemented and reviewed with the client." in criteria
    assert criteria[-1] == "Client approves the final deliverables."
    assert [item["id"] for item in body["acceptance_criteria"]][0] == "AC001"


def test_checklist_is_normalized_and_confirmation_tasks_are_added():
    body, _ = _analyze_with_fake()
    items = body["checklist"]
    by_task = {item["task"]: item for item in items}
    assert by_task["Create the contact form"]["status"] == "completed"
    assert by_task["Create the contact form"]["source_classification"] == "confirmed"
    assert by_task["Confirm blog scope"]["status"] == "in_progress"
    assert by_task["Confirm blog scope"]["source_classification"] == "to_be_confirmed"
    assert by_task["Confirm launch date"]["status"] == "not_started"
    assert by_task["Confirm launch date"]["source_classification"] == "to_be_confirmed"
    # Derived confirmation tasks for unresolved findings without an existing task.
    assert "Confirm online booking" in by_task
    assert "Confirm budget range" in by_task
    assert by_task["Confirm budget range"]["source_classification"] == "to_be_confirmed"
    assert any(task.lower().startswith("clarify") for task in by_task)
    assert [item["id"] for item in items] == [f"K{i:03d}" for i in range(1, len(items) + 1)]


def test_questions_are_sorted_by_priority_and_include_derived_items():
    body, _ = _analyze_with_fake()
    questions = body["client_questions"]
    priorities = [item["priority"] for item in questions]
    order = {"high": 0, "medium": 1, "low": 2}
    assert priorities == sorted(priorities, key=lambda value: order[value])
    assert questions[0]["question"] == "What is the launch date?"
    assert questions[0]["priority"] == "high"
    assert [item["id"] for item in questions] == [f"Q{i:03d}" for i in range(1, len(questions) + 1)]
    question_texts = [item["question"].lower() for item in questions]
    assert any("blog" in text for text in question_texts)
    assert any("budget" in text for text in question_texts)
    for item in questions:
        assert item["reason"]
        assert item["priority"] in {"high", "medium", "low"}
    # The AI already supplied a question for M001, so no duplicate derived question is added.
    assert sum("launch date" in text for text in question_texts) == 1


def test_summary_counts_match_lists_and_meta_reports_evidence_stats():
    body, _ = _analyze_with_fake()
    summary = body["summary"]
    assert summary["total_confirmed"] == len(body["confirmed"]) == 2
    assert summary["total_unclear"] == len(body["unclear"]) == 3
    assert summary["total_missing"] == len(body["missing"]) == 2
    assert summary["total_questions"] == len(body["client_questions"]) == 6
    assert summary["total_vague_phrases"] == len(body["vague_phrases"]) == 5
    assert summary["total_contradictions"] == len(body["potential_contradictions"]) == 1
    assert summary["total_dependencies"] == len(body["dependencies"]) == 2
    assert summary["total_checklist_items"] == len(body["checklist"]) == 7
    assert summary["needs_clarification"] is True

    meta = body["meta"]
    assert meta["evidence_quotes_verified"] == 5
    assert meta["evidence_quotes_rejected"] == 4
    assert len(meta["warnings"]) >= 4
    assert meta["analysed_at"]


def test_project_fields_are_returned_from_ai_output():
    body, _ = _analyze_with_fake()
    assert body["project_title"] == "Business Website"
    assert body["project_overview"].startswith("The client wants")
    assert body["project_objective"] == "To be confirmed with the client."


def test_project_fields_fall_back_when_ai_returns_empty():
    payload = raw_analysis_payload()
    payload["project_title"] = ""
    payload["project_overview"] = ""
    payload["project_objective"] = ""
    provider = FakeProvider([payload])
    client = make_client(provider=provider)
    body = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST}).json()
    assert body["project_title"] == "Website Project"
    assert body["project_overview"]
    assert body["project_objective"] == "To be confirmed with the client."


def test_ai_output_is_validated_for_structure():
    provider = FakeProvider([{"confirmed": [{"title": "", "source_quote": ""}], "missing": None}])
    client = make_client(provider=provider)
    response = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert response.status_code == 200
    body = response.json()
    assert body["confirmed"] == []
    assert body["missing"] == []
    assert body["summary"]["total_confirmed"] == 0


@pytest.mark.parametrize(
    "error, status, code",
    [
        (AIProviderNotConfiguredError(), 503, "ai_not_configured"),
        (AIProviderAuthError(), 502, "ai_auth_error"),
        (AIProviderRateLimitError(), 429, "ai_rate_limited"),
        (AIProviderTimeoutError(), 504, "ai_timeout"),
        (AIProviderUnavailableError(), 502, "ai_unavailable"),
        (AIResponseParseError(), 502, "ai_invalid_response"),
    ],
)
def test_provider_errors_return_friendly_structured_errors(error, status, code):
    provider = FakeProvider([error])
    client = make_client(provider=provider)
    response = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert response.status_code == status
    detail = response.json()["detail"]
    assert detail["code"] == code
    assert detail["message"]
    assert "Traceback" not in response.text
    assert "fake-provider" not in response.text
    # No fabricated analysis is returned on failure.
    assert "confirmed" not in response.json()


def test_provider_auth_error_message_does_not_leak_credentials():
    provider = FakeProvider([AIProviderAuthError(detail="Bearer sk-secret-key rejected")])
    client = make_client(make_settings(ai_api_key="sk-secret-key"), provider=provider)
    response = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert response.status_code == 502
    assert "sk-secret-key" not in response.text


def test_original_request_can_be_retried_after_provider_failure():
    provider = FakeProvider([AIProviderUnavailableError(), raw_analysis_payload()])
    client = make_client(provider=provider)
    first = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert first.status_code == 502
    second = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert second.status_code == 200
    assert len(provider.calls) == 2
    assert provider.calls[0]["user"] == provider.calls[1]["user"]
    assert SAMPLE_REQUEST in provider.calls[1]["user"]


def test_unconfigured_provider_without_fallback_returns_503():
    client = make_client(make_settings(ai_allow_dev_fallback=False))
    response = client.post("/api/analyze", json={"request_text": SAMPLE_REQUEST})
    assert response.status_code == 503
    detail = response.json()["detail"]
    assert detail["code"] == "ai_not_configured"
    assert "AI service is not configured" in detail["message"]


def test_unconfigured_provider_with_fallback_is_clearly_labelled():
    client = make_client(make_settings(ai_allow_dev_fallback=True))
    response = client.post("/api/analyze", json={"request_text": "Need an app."})
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["engine"] == "development_fallback"
    assert body["meta"]["is_ai_generated"] is False
    assert body["meta"]["provider"] == "development-fallback"
    assert "not AI analysis" in body["meta"]["fallback_notice"]
