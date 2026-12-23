"""Health and info endpoint tests."""

from __future__ import annotations

from tests.conftest import make_client, make_settings


def test_health_returns_service_info_without_secrets():
    client = make_client(
        make_settings(ai_provider="openai", ai_api_key="sk-super-secret-key", ai_model="gpt-test")
    )
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "BriefReady API"
    assert body["ai_provider"] == "openai"
    assert body["ai_model"] == "gpt-test"
    assert body["ai_configured"] is True
    assert body["dev_fallback_enabled"] is False
    assert "POST /api/analyze" in body["endpoints"]
    assert "POST /api/generate-brief" in body["endpoints"]
    assert "POST /api/generate-questions" in body["endpoints"]
    assert "sk-super-secret-key" not in response.text
    assert "api_key" not in response.text.lower()


def test_health_reports_unconfigured_provider():
    client = make_client(make_settings(ai_provider="openai", ai_api_key=""))
    body = client.get("/api/health").json()
    assert body["ai_configured"] is False
    assert body["dev_fallback_enabled"] is False


def test_root_endpoint_serves_frontend_spa():
    """The root "/" serves the built React SPA (index.html) so the app works
    as a single-origin deploy (e.g. Hugging Face Spaces, Docker). API routes
    under /api/* remain active and take priority over the SPA fallback."""
    client = make_client()
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers.get("content-type", "").startswith("text/html")
    body = response.text
    assert "<html" in body.lower()
    assert '<div id="root">' in body or 'id="root"' in body or 'root' in body
    # The SPA fallback also serves index.html for client-side routes.
    spa_response = client.get("/workspace")
    assert spa_response.status_code == 200
    assert spa_response.headers.get("content-type", "").startswith("text/html")


def test_unknown_route_returns_structured_error():
    client = make_client()
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    detail = response.json()["detail"]
    assert detail["code"] == "http_404"
    assert isinstance(detail["message"], str)
