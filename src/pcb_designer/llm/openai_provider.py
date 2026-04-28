"""OpenAI provider (also used as the base for local OpenAI-compatible servers)."""

from __future__ import annotations

import json
from typing import Any

from pcb_designer.llm.base import (
    LLMProvider,
    Message,
    StructuredCall,
    Tool,
    ToolCall,
)


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(
        self,
        model: str,
        api_key: str | None,
        base_url: str | None = None,
    ) -> None:
        from openai import OpenAI

        if not api_key:
            raise ValueError("API key is required for the OpenAI provider")
        self.model = model
        self._client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(
            api_key=api_key
        )

    def chat(
        self,
        messages: list[Message],
        *,
        system: str | None = None,
        tools: list[Tool] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> StructuredCall:
        oai_messages: list[dict[str, Any]] = []
        if system:
            oai_messages.append({"role": "system", "content": system})
        for m in messages:
            oai_messages.append(self._to_openai_msg(m))

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": oai_messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if tools:
            kwargs["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.input_schema,
                    },
                }
                for t in tools
            ]
        resp = self._client.chat.completions.create(**kwargs)
        choice = resp.choices[0].message

        tool_calls: list[ToolCall] = []
        for tc in choice.tool_calls or []:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {"_raw": tc.function.arguments}
            tool_calls.append(ToolCall(id=tc.id, name=tc.function.name, arguments=args))

        return StructuredCall(text=choice.content or "", tool_calls=tool_calls, raw=resp)

    @staticmethod
    def _to_openai_msg(m: Message) -> dict[str, Any]:
        if m.role == "tool":
            return {
                "role": "tool",
                "tool_call_id": m.tool_call_id or "",
                "content": m.content,
            }
        return {"role": m.role, "content": m.content}


class LocalOpenAIProvider(OpenAIProvider):
    """Identical wire format to OpenAI, just pointing at a local endpoint
    (Ollama, vLLM, LM Studio, llama.cpp server, etc.)."""

    name = "local"


class DeepSeekProvider(OpenAIProvider):
    """DeepSeek's API is OpenAI-compatible; same wire format, different base URL.

    Default base URL is ``https://api.deepseek.com/v1``. Common models are
    ``deepseek-chat`` and ``deepseek-reasoner``.
    """

    name = "deepseek"
    DEFAULT_BASE_URL = "https://api.deepseek.com/v1"

    def __init__(
        self,
        model: str,
        api_key: str | None,
        base_url: str | None = None,
    ) -> None:
        super().__init__(model=model, api_key=api_key, base_url=base_url or self.DEFAULT_BASE_URL)
