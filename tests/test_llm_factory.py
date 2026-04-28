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
        "deepseek_api_key": "test-key",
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


def test_factory_requires_deepseek_key() -> None:
    s = _settings(llm_provider="deepseek", deepseek_api_key=None)
    with pytest.raises(ValueError):
        build_provider(s)


def test_factory_builds_deepseek_provider_with_default_base_url() -> None:
    s = _settings(llm_provider="deepseek", llm_model="deepseek-chat")
    p = build_provider(s)
    assert p.name == "deepseek"
    assert p.model == "deepseek-chat"
    assert str(p._client.base_url).rstrip("/").endswith("api.deepseek.com/v1")


def test_factory_honours_deepseek_base_url_override() -> None:
    s = _settings(
        llm_provider="deepseek",
        llm_model="deepseek-chat",
        deepseek_base_url="https://proxy.example.com/v1",
    )
    p = build_provider(s)
    assert "proxy.example.com" in str(p._client.base_url)
