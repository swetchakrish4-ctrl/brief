"""Provider-independent LLM integration.

Supported providers:
- openai, groq, openrouter: OpenAI-compatible chat completions
- ollama: local OpenAI-compatible endpoint, no API key needed
- custom: any OpenAI-compatible endpoint via AI_BASE_URL
- gemini: Google Gemini generateContent API

API keys are read from environment variables on the backend only.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any, Optional

import httpx

from app.config import Settings
from app.utils.json_utils import JSONExtractionError, extract_json_object

logger = logging.getLogger("briefready.ai")


class AIProviderError(Exception):
    """Base error for AI provider failures with a safe user-facing message."""

    code = "ai_provider_error"
    status_code = 502
    default_message = "The AI service is not available right now. Please try again."

    def __init__(self, message: Optional[str] = None, *, detail: Optional[str] = None):
        super().__init__(message or self.default_message)
        self.message = message or self.default_message
        self.detail = detail


class AIProviderNotConfiguredError(AIProviderError):
    code = "ai_not_configured"
    status_code = 503
    default_message = (
        "The AI service is not configured on the server. "
        "Add an AI provider API key to the backend environment and try again."
    )


class AIProviderAuthError(AIProviderError):
    code = "ai_auth_error"
    status_code = 502
    default_message = (
        "The AI service rejected the server's credentials. "
        "Check the AI provider configuration and API key."
    )


class AIProviderRateLimitError(AIProviderError):
    code = "ai_rate_limited"
    status_code = 429
    default_message = "The AI service is busy right now. Please wait a moment and try again."


class AIProviderTimeoutError(AIProviderError):
    code = "ai_timeout"
    status_code = 504
    default_message = "The AI service took too long to respond. Please try again."


class AIProviderUnavailableError(AIProviderError):
    code = "ai_unavailable"
    status_code = 502
    default_message = "Could not get a response from the AI service. Please try again."


class AIResponseParseError(AIProviderError):
    code = "ai_invalid_response"
    status_code = 502
    default_message = "The AI service returned an unexpected response. Please try again."


class AIProvider(ABC):
    """Abstract async AI provider returning parsed JSON objects."""

    name: str = "abstract"
    model: str = ""

    @abstractmethod
    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Call the model and return a parsed JSON object."""

    async def aclose(self) -> None:  # pragma: no cover - optional cleanup hook
        return None


def _extract_choice_text(data: dict[str, Any]) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise AIResponseParseError(detail="Missing choices[0].message.content") from None
    if isinstance(content, list):
        # Some compatible APIs return content parts.
        text = "".join(
            str(part.get("text", "")) for part in content if isinstance(part, dict)
        )
        return text
    if not isinstance(content, str):
        raise AIResponseParseError(detail="Model content is not text")
    return content


def _extract_gemini_text(data: dict[str, Any]) -> str:
    try:
        parts = data["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError, TypeError):
        block_reason = data.get("promptFeedback", {}).get("blockReason") if isinstance(data, dict) else None
        raise AIResponseParseError(
            detail=f"Missing Gemini candidates content (blockReason={block_reason})"
        ) from None
    texts = [str(part.get("text", "")) for part in parts if isinstance(part, dict)]
    text = "".join(texts)
    if not text.strip():
        raise AIResponseParseError(detail="Gemini returned empty text")
    return text


def _safe_snippet(text: str, limit: int = 300) -> str:
    """Return a short, log-safe snippet. Used only for server-side debugging."""
    cleaned = " ".join(text.split())
    return cleaned[:limit]


async def _send_request(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
    parse_fn,
) -> dict[str, Any]:
    try:
        response = await client.request(method, url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        raise AIProviderTimeoutError(detail=type(exc).__name__) from exc
    except httpx.RequestError as exc:
        raise AIProviderUnavailableError(detail=type(exc).__name__) from exc

    status = response.status_code
    if status in (401, 403):
        raise AIProviderAuthError(detail=f"HTTP {status}")
    if status == 429:
        raise AIProviderRateLimitError(detail="HTTP 429")
    if status in (408, 504):
        raise AIProviderTimeoutError(detail=f"HTTP {status}")
    if status >= 500:
        logger.warning("AI provider returned server error: HTTP %s", status)
        raise AIProviderUnavailableError(detail=f"HTTP {status}")
    if status >= 400:
        body_snippet = _safe_snippet(response.text)
        if status == 400 and "api key" in body_snippet.lower():
            raise AIProviderAuthError(detail="HTTP 400 invalid API key")
        logger.warning("AI provider rejected request: HTTP %s", status)
        raise AIProviderError(detail=f"HTTP {status}: {body_snippet}")

    try:
        data = response.json()
    except ValueError as exc:
        raise AIResponseParseError(detail="Provider response was not JSON") from exc
    if not isinstance(data, dict):
        raise AIResponseParseError(detail="Provider response was not a JSON object")

    try:
        return parse_fn(data)
    except JSONExtractionError as exc:
        logger.warning("AI response JSON extraction failed: %s", exc)
        raise AIResponseParseError(detail=str(exc)) from exc


class OpenAICompatibleProvider(AIProvider):
    """Provider for OpenAI-compatible chat completions APIs."""

    def __init__(
        self,
        *,
        name: str,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        max_tokens: int = 4096,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self.name = name
        self.model = model
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._max_tokens = max_tokens
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout, connect=min(10.0, self._timeout)),
            transport=self._transport,
        )

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if not self._base_url:
            raise AIProviderNotConfiguredError(detail="Missing base URL")
        url = f"{self._base_url}/chat/completions"
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.1,
            "max_tokens": self._max_tokens,
            "response_format": {"type": "json_object"},
        }

        if "api.groq.com" in self._base_url:
            # The free tier counts prompt + max_tokens against 8,000 tokens a minute.
            estimate = (len(system_prompt) + len(user_prompt)) // 3
            payload["max_tokens"] = max(1500, min(self._max_tokens, 7500 - estimate))
            if "gpt-oss" in self.model:
                payload["reasoning_effort"] = "low"

        def parse(data: dict[str, Any]) -> dict[str, Any]:
            return extract_json_object(_extract_choice_text(data))

        async with self._client() as client:
            return await _send_request(
                client, "POST", url, headers=headers, payload=payload, parse_fn=parse
            )


class GeminiProvider(AIProvider):
    """Provider for Google Gemini generateContent API."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 45.0,
        max_tokens: int = 4096,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self.name = "gemini"
        self.model = model
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout_seconds
        self._max_tokens = max_tokens
        self._transport = transport

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout, connect=min(10.0, self._timeout)),
            transport=self._transport,
        )

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        if not self._api_key:
            raise AIProviderNotConfiguredError(detail="Missing Gemini API key")
        url = f"{self._base_url}/models/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        payload: dict[str, Any] = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "maxOutputTokens": self._max_tokens,
                "responseMimeType": "application/json",
            },
        }

        def parse(data: dict[str, Any]) -> dict[str, Any]:
            return extract_json_object(_extract_gemini_text(data))

        async with self._client() as client:
            return await _send_request(
                client, "POST", url, headers=headers, payload=payload, parse_fn=parse
            )


class UnconfiguredProvider(AIProvider):
    """Placeholder used when no AI credentials are configured."""

    def __init__(self, provider_name: str, model: str):
        self.name = provider_name
        self.model = model

    async def complete_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        raise AIProviderNotConfiguredError(detail=f"Provider '{self.name}' has no API key configured")


def build_provider(settings: Settings) -> AIProvider:
    """Create the configured AI provider from settings."""
    provider = settings.ai_provider
    model = settings.resolved_model
    base_url = settings.resolved_base_url

    if not settings.provider_configured:
        logger.warning(
            "AI provider '%s' is not configured; set AI_API_KEY or enable AI_ALLOW_DEV_FALLBACK for development.",
            provider,
        )
        return UnconfiguredProvider(provider, model)

    if provider == "gemini":
        return GeminiProvider(
            api_key=settings.ai_api_key.strip(),
            base_url=base_url,
            model=model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_tokens=settings.ai_max_output_tokens,
        )

    return OpenAICompatibleProvider(
        name=provider,
        api_key=settings.ai_api_key.strip(),
        base_url=base_url,
        model=model,
        timeout_seconds=settings.ai_timeout_seconds,
        max_tokens=settings.ai_max_output_tokens,
    )
