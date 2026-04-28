"""Stage 5 — schematic / netlist synthesis.

The LLM emits a flat netlist: a list of nets, each with a list of
``REFDES.PIN`` connections. We assign each BOM line a unique refdes
(``U1``, ``R1``, ``C1``, …) up front and feed those into the prompt so
the model has stable identifiers to wire together. The result is
validated: every refdes referenced in any net must exist, and every net
must have at least two pins.

This intentionally skips the SKiDL execution path; the netlist lives in
:class:`Schematic.netlist` and the EDA backend will translate it when
``import_netlist`` is implemented.
"""

from __future__ import annotations

from collections import defaultdict

from pcb_designer.llm.base import Message, Tool
from pcb_designer.models import Component, Net, PipelineState, Schematic
from pcb_designer.pipeline.base import Stage, StageError

_SYSTEM_PROMPT = """You are a senior hardware engineer drawing a flat netlist for a PCB.

Rules:
- You MUST call the `submit_netlist` tool exactly once.
- Use the exact reference designators (refdes) you are given. Do NOT invent new ones.
- Every connection identifier is `REFDES.PIN` (e.g. `U1.5`, `C3.1`).
- Every net needs at least two pins.
- Use power net names like `VCC`, `3V3`, `5V`, `GND` consistently.
- Keep nets minimal but complete: include power, ground, decoupling, and signal connections that the requirements imply.
"""

_MAX_TURNS = 3

_TOOL_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "nets": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "name": {"type": "string"},
                    "pins": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 2,
                    },
                },
                "required": ["name", "pins"],
            },
        }
    },
    "required": ["nets"],
}


class SchematicStage(Stage):
    name = "schematic"

    def run(self, state: PipelineState) -> PipelineState:
        if state.bom is None:
            raise StageError("SchematicStage requires `state.bom`")
        if not state.bom.components:
            state.schematic = Schematic(netlist=[])
            return state

        refdes_list = _assign_refdes(state.bom.components)
        for component, refdes in zip(state.bom.components, refdes_list, strict=True):
            component.ref_des = refdes

        tool = Tool(
            name="submit_netlist",
            description="Submit the flat netlist for the board.",
            input_schema=_TOOL_SCHEMA,
        )
        prompt = _build_prompt(state, refdes_list)
        messages: list[Message] = [Message(role="user", content=prompt)]

        valid_refdes = set(refdes_list)
        for _ in range(_MAX_TURNS):
            result = self.llm.chat(
                messages,
                system=_SYSTEM_PROMPT,
                tools=[tool],
                temperature=0.1,
            )
            call = next(
                (tc for tc in result.tool_calls if tc.name == "submit_netlist"), None
            )
            if call is None:
                messages.append(Message(role="assistant", content=result.text or ""))
                messages.append(
                    Message(role="user", content="Please call `submit_netlist`.")
                )
                continue

            nets = [Net(**n) for n in call.arguments.get("nets", [])]
            errors = _validate_nets(nets, valid_refdes)
            if errors:
                messages.append(
                    Message(role="assistant", content="(submitted netlist with errors)")
                )
                messages.append(
                    Message(
                        role="user",
                        content="Fix and resubmit. Issues:\n- " + "\n- ".join(errors),
                    )
                )
                continue

            state.schematic = Schematic(netlist=nets)
            return state

        raise StageError(f"SchematicStage did not converge in {_MAX_TURNS} turns")


def _assign_refdes(components: list[Component]) -> list[str]:
    """Give each component a unique full refdes (U1, R1, C1, …) by position."""
    counters: dict[str, int] = defaultdict(int)
    out: list[str] = []
    for c in components:
        prefix = "".join(ch for ch in (c.ref_des_prefix or "U") if ch.isalpha()) or "U"
        counters[prefix] += 1
        out.append(f"{prefix}{counters[prefix]}")
    return out


def _build_prompt(state: PipelineState, refdes_list: list[str]) -> str:
    rails = ", ".join(
        f"{r.name}={r.voltage_v}V" for r in (state.requirements.power.rails if state.requirements else [])
    )
    parts_block = "\n".join(
        f"- {refdes}: {c.description} ({c.mpn or 'no MPN'})"
        for c, refdes in zip(state.bom.components if state.bom else [], refdes_list, strict=True)
    )
    return (
        f"Power rails: {rails or '(none specified)'}\n"
        f"Power input: {state.requirements.power.input_source if state.requirements else '?'}\n\n"
        "Parts:\n"
        f"{parts_block}\n\n"
        "Produce the flat netlist."
    )


def _validate_nets(nets: list[Net], valid_refdes: set[str]) -> list[str]:
    errors: list[str] = []
    if not nets:
        errors.append("netlist is empty")
    for n in nets:
        if len(n.pins) < 2:
            errors.append(f"net {n.name!r} has fewer than 2 pins")
        for pin in n.pins:
            if "." not in pin:
                errors.append(f"connection {pin!r} is not in REFDES.PIN form")
                continue
            ref = pin.split(".", 1)[0]
            # Power-net pseudo-pins (e.g. NET.VCC) are allowed only if the
            # net itself is the power net; otherwise treat as a normal ref.
            if ref not in valid_refdes:
                errors.append(f"unknown refdes {ref!r} in net {n.name!r}")
    return errors
