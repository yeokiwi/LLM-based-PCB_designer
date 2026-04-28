"""Stage 1 — natural language to a structured :class:`BoardRequirements`.

This is the only stage that is fully wired end-to-end in the v0.1.0 skeleton.
It works by exposing a single tool, ``submit_requirements``, whose JSON
Schema is generated from the Pydantic model. The LLM is instructed to call
the tool exactly once. We loop until it does, then validate.
"""

from __future__ import annotations

from pcb_designer.llm.base import Message, Tool
from pcb_designer.models import BoardRequirements, PipelineState
from pcb_designer.pipeline._schema import pydantic_to_tool_schema
from pcb_designer.pipeline.base import Stage, StageError

_SYSTEM_PROMPT = """You are a senior hardware engineer helping translate a customer's natural-language board description into a structured requirements specification.

Rules:
- You MUST call the `submit_requirements` tool exactly once with your final answer.
- Make reasonable engineering assumptions when the user is vague, and record those assumptions in the `notes` field.
- Default to a 2-layer board unless the description implies otherwise (high-speed, RF, dense BGA, etc.).
- Power rails should be the rails the board itself produces, not the input source.
- Keep functional blocks coarse-grained ("MCU", "USB-C power input", "IMU"), not individual components.
"""

_MAX_TURNS = 4


class RequirementsStage(Stage):
    name = "requirements"

    def run(self, state: PipelineState) -> PipelineState:
        tool = Tool(
            name="submit_requirements",
            description="Submit the structured board requirements derived from the user's description.",
            input_schema=pydantic_to_tool_schema(BoardRequirements),
        )
        messages: list[Message] = [
            Message(role="user", content=state.user_prompt),
        ]

        for _ in range(_MAX_TURNS):
            result = self.llm.chat(
                messages,
                system=_SYSTEM_PROMPT,
                tools=[tool],
                temperature=0.1,
            )
            submit = next(
                (tc for tc in result.tool_calls if tc.name == "submit_requirements"),
                None,
            )
            if submit is not None:
                state.requirements = BoardRequirements.model_validate(submit.arguments)
                return state

            # Model replied with text instead of calling the tool — nudge it.
            messages.append(Message(role="assistant", content=result.text or ""))
            messages.append(
                Message(
                    role="user",
                    content="Please call the `submit_requirements` tool with your structured answer.",
                )
            )

        raise StageError(
            f"LLM did not call submit_requirements within {_MAX_TURNS} turns"
        )
