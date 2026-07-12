"""Configuration helpers for EcoSphere AI."""

from __future__ import annotations

import os


def get_ai_api_key(provider: str) -> str | None:
    """Return the AI API key for a provider from environment variables."""
    provider_env_map = {
        "mistral": "MISTRAL_API_KEY",
        "huggingface": "HUGGINGFACE_API_KEY",
    }
    env_var = provider_env_map.get(provider)
    return os.getenv(env_var) if env_var else None


def is_truthy(value: str | bool | None) -> bool:
    """Interpret common truthy configuration values."""
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "on"}
