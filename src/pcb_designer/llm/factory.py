"""Selects an :class:`LLMProvider` from :class:`Settings`."""

from __future__ import annotations

from pcb_designer.config import Settings
from pcb_designer.llm.base import LLMProvider


def build_provider(settings: Settings) -> LLMProvider:
    provider = settings.llm_provider
    model = settings.llm_model

    if provider == "anthropic":
        from pcb_designer.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(model=model, api_key=settings.anthropic_api_key)

    if provider == "openai":
        from pcb_designer.llm.openai_provider import OpenAIProvider

        return OpenAIProvider(model=model, api_key=settings.openai_api_key)

    if provider == "local":
        from pcb_designer.llm.openai_provider import LocalOpenAIProvider

        return LocalOpenAIProvider(
            model=model,
            api_key=settings.local_api_key,
            base_url=settings.local_base_url,
        )

    if provider == "deepseek":
        from pcb_designer.llm.openai_provider import DeepSeekProvider

        return DeepSeekProvider(
            model=model,
            api_key=settings.deepseek_api_key,
            base_url=settings.deepseek_base_url,
        )

    raise ValueError(f"Unknown LLM provider: {provider!r}")
