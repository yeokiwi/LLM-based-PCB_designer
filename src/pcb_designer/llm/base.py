"""Provider-agnostic LLM interface.

The pipeline calls providers through this interface only. Each concrete
provider (Anthropic, OpenAI, local OpenAI-compatible) maps these primitives
onto its native API. Tools use a normalized JSON-Schema shape that both
Anthropic and OpenAI accept with minor adjustments.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]


@dataclass
class Message:
    role: Role
    content: str
    tool_call_id: str | None = None
    tool_name: str | None = None


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ToolResult:
    tool_call_id: str
    content: str


@dataclass
class StructuredCall:
    """Result of a single LLM turn: assistant text plus any tool calls."""

    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: Any = None


class LLMProvider(ABC):
    """Abstract chat provider supporting tool use."""

    name: str = "base"
    model: str = ""

    @abstractmethod
    def chat(
        self,
        messages: list[Message],
        *,
        system: str | None = None,
        tools: list[Tool] | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.2,
    ) -> StructuredCall:
        """Run a single chat turn. Tool execution is the caller's job."""
