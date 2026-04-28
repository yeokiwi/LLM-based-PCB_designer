"""Tests for the LLM provider factory."""

from __future__ import annotations

import pytest

from pcb_designer.config import Settings
from pcb_designer.llm import build_provider


def _settings(**overrides) -> Settings:
    base = {
        "llm_provider": "anthropic",
        "llm_model": "claude-sonnet-4-6",
        "anthropic_api_key": "test-key",
        "openai_api_key": "test-key",
    }
    base.update(overrides)
    return Settings(_env_file=None, **base)  # type: ignore[arg-type]


def test_factory_rejects_unknown_provider() -> None:
    s = _settings()
    s.llm_provider = "nope"  # type: ignore[assignment]
    with pytest.raises(ValueError):
        build_provider(s)


def test_factory_requires_anthropic_key() -> None:
    s = _settings(anthropic_api_key=None)
    with pytest.raises(ValueError):
        build_provider(s)


def test_factory_requires_openai_key() -> None:
    s = _settings(llm_provider="openai", openai_api_key=None)
    with pytest.raises(ValueError):
        build_provider(s)
