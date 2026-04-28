"""Stage 4 — footprint assignment.

The LLM is asked to map each BOM line to a KiCad standard-library
footprint identifier (e.g. ``Package_QFP:LQFP-64_10x10mm_P0.5mm``). We
validate the response by ensuring every BOM MPN was covered. A future
revision will resolve names against an actual KiCad ``.pretty`` library
and fall back to datasheet-driven generation when nothing matches.
"""

from __future__ import annotations

from pcb_designer.llm.base import Message, Tool
from pcb_designer.models import Component, Footprint, PipelineState
from pcb_designer.pipeline.base import Stage, StageError

_SYSTEM_PROMPT = """You assign KiCad standard-library footprints to electronic parts.

Rules:
- You MUST call the `assign_footprints` tool exactly once.
- Use canonical KiCad 8 standard-library identifiers in `LIBRARY:NAME` form
  (e.g. `Package_QFP:LQFP-48_7x7mm_P0.5mm`, `Resistor_SMD:R_0603_1608Metric`).
- Provide one entry per input MPN; do not invent extra parts.
- If a part has no obvious standard-library footprint, return your best
  guess and set `confidence` to "low".
"""

_MAX_TURNS = 3

_TOOL_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "assignments": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "mpn": {"type": "string"},
                    "footprint": {
                        "type": "string",
                        "description": "KiCad standard-library footprint, e.g. Package_QFP:LQFP-64_10x10mm_P0.5mm",
                    },
                    "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                },
                "required": ["mpn", "footprint"],
            },
        }
    },
    "required": ["assignments"],
}


class FootprintStage(Stage):
    name = "footprint"

    def run(self, state: PipelineState) -> PipelineState:
        if state.bom is None:
            raise StageError("FootprintStage requires `state.bom`")
        if not state.bom.components:
            return state

        tool = Tool(
            name="assign_footprints",
            description="Assign a KiCad standard-library footprint to each BOM part.",
            input_schema=_TOOL_SCHEMA,
        )
        prompt = (
            "Assign a footprint to each of these parts:\n\n"
            + _render_parts(state.bom.components)
        )
        messages: list[Message] = [Message(role="user", content=prompt)]

        wanted = {c.mpn for c in state.bom.components if c.mpn}
        for _ in range(_MAX_TURNS):
            result = self.llm.chat(
                messages,
                system=_SYSTEM_PROMPT,
                tools=[tool],
                temperature=0.1,
            )
            call = next(
                (tc for tc in result.tool_calls if tc.name == "assign_footprints"), None
            )
            if call is None:
                messages.append(Message(role="assistant", content=result.text or ""))
                messages.append(
                    Message(
                        role="user",
                        content="Please call the `assign_footprints` tool.",
                    )
                )
                continue

            assignments = {a["mpn"]: a["footprint"] for a in call.arguments.get("assignments", [])}
            missing = wanted - assignments.keys()
            if missing:
                messages.append(
                    Message(role="assistant", content="(submitted partial assignments)")
                )
                messages.append(
                    Message(
                        role="user",
                        content=(
                            f"Missing footprints for: {sorted(missing)}. "
                            "Resubmit `assign_footprints` covering every MPN."
                        ),
                    )
                )
                continue

            state.footprints = [
                Footprint(component_mpn=mpn, name=name, source="library")
                for mpn, name in assignments.items()
            ]
            return state

        raise StageError(f"FootprintStage did not converge in {_MAX_TURNS} turns")


def _render_parts(components: list[Component]) -> str:
    lines = []
    for c in components:
        if not c.mpn:
            continue
        hint = f" (hint: {c.footprint_hint})" if c.footprint_hint else ""
        lines.append(f"- {c.mpn} — {c.description}{hint}")
    return "\n".join(lines)
