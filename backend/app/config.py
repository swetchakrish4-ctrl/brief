"""Application configuration loaded from environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

AIProviderName = Literal["openai", "groq", "openrouter", "gemini", "ollama", "custom"]

DEFAULT_BASE_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "ollama": "http://localhost:11434/v1",
    "custom": "",
}

DEFAULT_MODELS: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "groq": "llama-3.3-70b-versatile",
    "openrouter": "openai/gpt-4o-mini",
    "gemini": "gemini-2.0-flash",
    "ollama": "llama3.1",
    "custom": "gpt-4o-mini",
}

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Runtime settings. Values come from environment variables or backend/.env."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "BriefReady API"
    app_version: str = "1.0.0"
    app_env: str = "development"

    # AI provider configuration
    ai_provider: AIProviderName = "openai"
    ai_api_key: str = ""
    ai_model: str = ""
    ai_base_url: str = ""
    ai_timeout_seconds: float = 45.0
    ai_max_output_tokens: int = 4096
    ai_allow_dev_fallback: bool = False

    # HTTP / validation configuration
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    min_request_chars: int = 10
    max_request_chars: int = 10_000

    @property
    def resolved_base_url(self) -> str:
        if self.ai_base_url.strip():
            return self.ai_base_url.strip().rstrip("/")
        return DEFAULT_BASE_URLS.get(self.ai_provider, "")

    @property
    def resolved_model(self) -> str:
        if self.ai_model.strip():
            return self.ai_model.strip()
        return DEFAULT_MODELS.get(self.ai_provider, "")

    @property
    def provider_configured(self) -> bool:
        if self.ai_provider == "ollama":
            return True
        if self.ai_provider == "custom":
            return bool(self.ai_base_url.strip())
        return bool(self.ai_api_key.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [item.strip() for item in self.cors_origins.split(",") if item.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def is_production(self) -> bool:
        return self.app_env.strip().lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
