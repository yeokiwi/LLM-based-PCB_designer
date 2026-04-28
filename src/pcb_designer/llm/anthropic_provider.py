"""Anthropic Claude provider with prompt caching on the system prompt."""

from __future__ import annotations

import uuid
from typing import Any

from pcb_designer.llm.base import (
    LLMProvider,
    Message,
    StructuredCall,
    Tool,
    ToolCall,
)


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, model: str, api_key: str | None) -> None:
        from anthropic import Anthropic  # local import keeps optional deps lazy

        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required for the anthropic provider")
        self.model = model
        self._client = Anthropic(api_key=api_key)

    def chat(
        self,
        messages: list[Message],
        *,
        system: str | None = None,
        tools: list[Tool] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> StructuredCall:
        anth_messages = [self._to_anthropic_msg(m) for m in messages]
        kwargs: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": anth_messages,
        }
        if system is not None:
            kwargs["system"] = [
                {"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}
            ]
        if tools:
            kwargs["tools"] = [
                {
                    "name": t.name,
                    "description": t.description,
                    "input_schema": t.input_schema,
                }
                for t in tools
            ]
        resp = self._client.messages.create(**kwargs)

        text_parts: list[str] = []
        tool_calls: list[ToolCall] = []
        for block in resp.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_calls.append(
                    ToolCall(id=block.id, name=block.name, arguments=dict(block.input))
                )
        return StructuredCall(text="".join(text_parts), tool_calls=tool_calls, raw=resp)

    @staticmethod
    def _to_anthropic_msg(m: Message) -> dict[str, Any]:
        if m.role == "tool":
            return {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": m.tool_call_id or str(uuid.uuid4()),
                        "content": m.content,
                    }
                ],
            }
        if m.role in ("user", "assistant"):
            return {"role": m.role, "content": m.content}
        # System messages are passed via the top-level `system` kwarg, so they
        # should not appear in the messages list. Treat as user fallback.
        return {"role": "user", "content": m.content}
