"""Test doubles."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pcb_designer.llm.base import LLMProvider, Message, StructuredCall, Tool, ToolCall


class FakeLLM(LLMProvider):
    """Returns canned ``StructuredCall`` objects in order. Each ``chat`` call
    consumes the next one, or invokes a callable that builds it from the input.
    """

    name = "fake"

    def __init__(
        self,
        responses: list[StructuredCall | Callable[[list[Message]], StructuredCall]],
    ) -> None:
        self.model = "fake"
        self._responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def chat(
        self,
        messages: list[Message],
        *,
        system: str | None = None,
        tools: list[Tool] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> StructuredCall:
        self.calls.append(
            {"messages": messages, "system": system, "tools": tools}
        )
        if not self._responses:
            raise AssertionError("FakeLLM ran out of canned responses")
        next_resp = self._responses.pop(0)
        if callable(next_resp):
            return next_resp(messages)
        return next_resp


def tool_call(name: str, arguments: dict[str, Any], call_id: str = "t1") -> ToolCall:
    return ToolCall(id=call_id, name=name, arguments=arguments)
