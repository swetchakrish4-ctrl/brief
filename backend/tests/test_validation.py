"""Input validation tests for POST /api/analyze."""

from __future__ import annotations

import pytest

from tests.conftest import FakeProvider, make_client, make_settings, raw_analysis_payload


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   ",
        "\n\t  \n",
        "Hi",
        "Need app",
        "x" * 10_001,
    ],
)
def test_invalid_request_text_is_rejected_without_calling_ai(text):
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)
    response = client.post("/api/analyze", json={"request_text": text})
    assert response.status_code == 422
    detail = response.json()["detail"]
    assert detail["code"] == "invalid_input"
    assert detail["message"]
    assert provider.calls == []


def test_missing_field_and_wrong_type_are_rejected_without_calling_ai():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)

    missing = client.post("/api/analyze", json={})
    assert missing.status_code == 422
    assert missing.json()["detail"]["code"] == "validation_error"
    assert "request_text" in missing.json()["detail"]["message"]

    wrong_type = client.post("/api/analyze", json={"request_text": 12345})
    assert wrong_type.status_code == 422
    assert wrong_type.json()["detail"]["code"] == "validation_error"

    invalid_json = client.post(
        "/api/analyze", content="{not json", headers={"Content-Type": "application/json"}
    )
    assert invalid_json.status_code == 422
    assert provider.calls == []


def test_minimum_length_boundary_is_accepted():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)
    response = client.post("/api/analyze", json={"request_text": "Need an app."})
    assert response.status_code == 200
    assert len(provider.calls) == 1
    assert "Need an app." in provider.calls[0]["user"]


def test_maximum_length_boundary_is_accepted():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)
    text = "a" * 10_000
    response = client.post("/api/analyze", json={"request_text": text})
    assert response.status_code == 200
    assert len(provider.calls) == 1


def test_special_characters_and_multiple_paragraphs_are_preserved():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)
    text = (
        "Hello!\n\nWe need a café website — with ₹ pricing, \"quotes\", emoji 🎉 "
        "and <script>alert(1)</script> text.\n\nThanks."
    )
    response = client.post("/api/analyze", json={"request_text": text})
    assert response.status_code == 200
    assert text in provider.calls[0]["user"]


def test_custom_limits_from_settings_are_applied():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(
        make_settings(min_request_chars=20, max_request_chars=50), provider=provider
    )
    too_short = client.post("/api/analyze", json={"request_text": "short request"})
    assert too_short.status_code == 422
    too_long = client.post("/api/analyze", json={"request_text": "x" * 51})
    assert too_long.status_code == 422
    assert "50" in too_long.json()["detail"]["message"]
    assert provider.calls == []


def test_error_message_does_not_echo_request_content():
    provider = FakeProvider([raw_analysis_payload()])
    client = make_client(provider=provider)
    secret = "confidential-project-name"
    response = client.post("/api/analyze", json={"request_text": f"  {secret[:3]}  "})
    assert response.status_code == 422
    assert secret not in response.text
