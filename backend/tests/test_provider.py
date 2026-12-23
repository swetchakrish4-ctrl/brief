"""AI provider integration tests using httpx.MockTransport."""

from __future__ import annotations

import json

import httpx
import pytest

from app.config import Settings
from app.services.ai_provider import (
    AIProviderAuthError,
    AIProviderError,
    AIProviderNotConfiguredError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
    AIProviderUnavailableError,
    AIResponseParseError,
    GeminiProvider,
    OpenAICompatibleProvider,
    UnconfiguredProvider,
    build_provider,
)
from tests.conftest import make_settings


def _openai_success(content: str, status: int = 200) -> httpx.Response:
    return httpx.Response(
        status, json={"choices": [{"message": {"role": "assistant", "content": content}}]}
    )


def _provider(handler, **overrides):
    kwargs = {
        "name": "openai",
        "api_key": "test-key",
        "base_url": "https://api.example.com/v1",
        "model": "test-model",
        "timeout_seconds": 3.0,
        "max_tokens": 2048,
    }
    kwargs.update(overrides)
    transport = httpx.MockTransport(handler)
    return OpenAICompatibleProvider(transport=transport, **kwargs)


@pytest.mark.asyncio
async def test_openai_compatible_success_sends_expected_request_and_parses_json():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = dict(request.headers)
        captured["payload"] = json.loads(request.content.decode())
        return _openai_success('```json\n{"ok": true, "items": [1, 2]}\n```')

    provider = _provider(handler)
    result = await provider.complete_json("system prompt", "user prompt")
    assert result == {"ok": True, "items": [1, 2]}
    assert captured["url"] == "https://api.example.com/v1/chat/completions"
    assert captured["headers"]["authorization"] == "Bearer test-key"
    payload = captured["payload"]
    assert payload["model"] == "test-model"
    assert payload["max_tokens"] == 2048
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["messages"] == [
        {"role": "system", "content": "system prompt"},
        {"role": "user", "content": "user prompt"},
    ]


@pytest.mark.asyncio
async def test_openai_compatible_parses_chatty_json_response():
    provider = _provider(
        lambda request: _openai_success('Here is the result:\n{"answer": "yes"}')
    )
    assert await provider.complete_json("s", "u") == {"answer": "yes"}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status, expected",
    [
        (401, AIProviderAuthError),
        (403, AIProviderAuthError),
        (429, AIProviderRateLimitError),
        (500, AIProviderUnavailableError),
        (503, AIProviderUnavailableError),
        (408, AIProviderTimeoutError),
        (504, AIProviderTimeoutError),
        (400, AIProviderError),
    ],
)
async def test_openai_compatible_maps_http_errors(status, expected):
    provider = _provider(lambda request: httpx.Response(status, text="upstream error details"))
    with pytest.raises(expected) as excinfo:
        await provider.complete_json("s", "u")
    error = excinfo.value
    assert "test-key" not in error.message
    assert "upstream error details" not in error.message


@pytest.mark.asyncio
async def test_openai_compatible_maps_timeout_and_connection_errors():
    def timeout_handler(request):
        raise httpx.ReadTimeout("timed out", request=request)

    def connect_handler(request):
        raise httpx.ConnectError("connection refused", request=request)

    with pytest.raises(AIProviderTimeoutError):
        await _provider(timeout_handler).complete_json("s", "u")
    with pytest.raises(AIProviderUnavailableError):
        await _provider(connect_handler).complete_json("s", "u")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"unexpected": "shape"}),
        _openai_success("This is not JSON at all."),
        _openai_success(""),
        httpx.Response(200, json={"choices": [{"message": {"content": None}}]}),
    ],
)
async def test_openai_compatible_parse_and_shape_errors(response):
    provider = _provider(lambda request: response)
    with pytest.raises(AIResponseParseError):
        await provider.complete_json("s", "u")


@pytest.mark.asyncio
async def test_openai_compatible_invalid_key_message_maps_to_auth_error():
    provider = _provider(
        lambda request: httpx.Response(400, json={"error": {"message": "Incorrect API key provided"}})
    )
    with pytest.raises(AIProviderAuthError):
        await provider.complete_json("s", "u")


@pytest.mark.asyncio
async def test_ollama_style_provider_omits_authorization_header_when_no_key():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["headers"] = dict(request.headers)
        return _openai_success('{"ok": true}')

    provider = _provider(handler, name="ollama", api_key="", base_url="http://localhost:11434/v1")
    result = await provider.complete_json("s", "u")
    assert result == {"ok": True}
    assert "authorization" not in captured["headers"]


@pytest.mark.asyncio
async def test_gemini_success_and_headers():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = dict(request.headers)
        captured["payload"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}}]},
        )

    provider = GeminiProvider(
        api_key="gem-key",
        base_url="https://generativelanguage.googleapis.com/v1beta",
        model="gemini-2.0-flash",
        transport=httpx.MockTransport(handler),
    )
    result = await provider.complete_json("system", "user")
    assert result == {"ok": True}
    assert captured["url"].endswith("/models/gemini-2.0-flash:generateContent")
    assert captured["headers"]["x-goog-api-key"] == "gem-key"
    assert "key=" not in captured["url"]
    assert captured["payload"]["system_instruction"]["parts"][0]["text"] == "system"
    assert captured["payload"]["generationConfig"]["responseMimeType"] == "application/json"


@pytest.mark.asyncio
async def test_gemini_error_mapping_and_parse_errors():
    def auth_handler(request):
        return httpx.Response(403, text="forbidden")

    def bad_handler(request):
        return httpx.Response(200, json={"candidates": []})

    provider_auth = GeminiProvider(
        api_key="gem-key",
        base_url="https://gem.example.com/v1beta",
        model="gemini-2.0-flash",
        transport=httpx.MockTransport(auth_handler),
    )
    with pytest.raises(AIProviderAuthError):
        await provider_auth.complete_json("s", "u")

    provider_bad = GeminiProvider(
        api_key="gem-key",
        base_url="https://gem.example.com/v1beta",
        model="gemini-2.0-flash",
        transport=httpx.MockTransport(bad_handler),
    )
    with pytest.raises(AIResponseParseError):
        await provider_bad.complete_json("s", "u")


def test_build_provider_returns_unconfigured_without_key():
    settings = make_settings(ai_provider="openai", ai_api_key="")
    provider = build_provider(settings)
    assert isinstance(provider, UnconfiguredProvider)
    assert settings.provider_configured is False


@pytest.mark.asyncio
async def test_unconfigured_provider_raises_not_configured_error():
    provider = UnconfiguredProvider("openai", "gpt-4o-mini")
    with pytest.raises(AIProviderNotConfiguredError):
        await provider.complete_json("s", "u")


def test_build_provider_selects_provider_and_defaults():
    openai_provider = build_provider(make_settings(ai_provider="openai", ai_api_key="key"))
    assert isinstance(openai_provider, OpenAICompatibleProvider)
    assert openai_provider.name == "openai"
    assert openai_provider.model == "gpt-4o-mini"

    groq_provider = build_provider(make_settings(ai_provider="groq", ai_api_key="key"))
    assert groq_provider.name == "groq"
    assert groq_provider.model == "llama-3.3-70b-versatile"

    gemini_provider = build_provider(make_settings(ai_provider="gemini", ai_api_key="key"))
    assert isinstance(gemini_provider, GeminiProvider)
    assert gemini_provider.model == "gemini-2.0-flash"

    ollama_provider = build_provider(make_settings(ai_provider="ollama", ai_api_key=""))
    assert isinstance(ollama_provider, OpenAICompatibleProvider)
    assert ollama_provider.name == "ollama"

    custom_unconfigured = build_provider(
        make_settings(ai_provider="custom", ai_base_url="", ai_api_key="key")
    )
    assert isinstance(custom_unconfigured, UnconfiguredProvider)

    custom_provider = build_provider(
        make_settings(
            ai_provider="custom",
            ai_base_url="https://my-llm.example.com/v1",
            ai_model="my-model",
            ai_api_key="key",
        )
    )
    assert isinstance(custom_provider, OpenAICompatibleProvider)
    assert custom_provider.model == "my-model"

    overridden = build_provider(
        make_settings(ai_provider="openai", ai_api_key="key", ai_model="gpt-custom")
    )
    assert overridden.model == "gpt-custom"
