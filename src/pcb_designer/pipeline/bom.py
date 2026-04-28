"""Stage 2 — requirements to BOM.

The LLM proposes candidate parts via a ``submit_bom`` tool. Every MPN is
checked against the configured :class:`Distributor`; if any are unbuyable,
the LLM is asked to revise. The loop terminates when every part resolves,
or after :data:`_MAX_ROUNDS`.
"""

from __future__ import annotations

import json

from pcb_designer.config import Settings
from pcb_designer.distributor.base import Distributor
from pcb_designer.distributor.stub import StubDistributor
from pcb_designer.llm.base import LLMProvider, Message, Tool
from pcb_designer.models import BillOfMaterials, Component, PipelineState
from pcb_designer.pipeline._schema import pydantic_to_tool_schema
from pcb_designer.pipeline.base import Stage, StageError

_SYSTEM_PROMPT = """You are a senior hardware engineer choosing parts for a PCB given a structured set of board requirements.

Rules:
- You MUST call the `submit_bom` tool exactly once per turn with your candidate bill of materials.
- Use real, currently-produced manufacturer part numbers (MPNs) when you can.
- Cover every functional block in the requirements. Add the supporting passives (decoupling caps, pull-ups, etc.) you would expect for each active part.
- Keep it minimal: do not add parts the requirements do not justify.
- If a previous attempt is reported as having unavailable parts, replace those parts with comparable in-stock alternatives and resubmit.
"""

_MAX_ROUNDS = 4


class BomStage(Stage):
    name = "bom"

    def __init__(
        self,
        llm: LLMProvider,
        settings: Settings,
        distributor: Distributor | None = None,
    ) -> None:
        super().__init__(llm, settings)
        self.distributor = distributor or StubDistributor()

    def run(self, state: PipelineState) -> PipelineState:
        if state.requirements is None:
            raise StageError("BomStage requires `state.requirements`")

        tool = Tool(
            name="submit_bom",
            description="Submit a candidate bill of materials for the board.",
            input_schema=pydantic_to_tool_schema(BillOfMaterials),
        )

        user_msg = (
            "Here is the structured board requirements spec. Choose parts.\n\n"
            f"{state.requirements.model_dump_json(indent=2)}"
        )
        messages: list[Message] = [Message(role="user", content=user_msg)]

        for _ in range(_MAX_ROUNDS):
            result = self.llm.chat(
                messages,
                system=_SYSTEM_PROMPT,
                tools=[tool],
                temperature=0.2,
            )
            submit = next(
                (tc for tc in result.tool_calls if tc.name == "submit_bom"), None
            )
            if submit is None:
                messages.append(Message(role="assistant", content=result.text or ""))
                messages.append(
                    Message(
                        role="user",
                        content="Please call the `submit_bom` tool with your candidate BOM.",
                    )
                )
                continue

            bom = BillOfMaterials.model_validate(submit.arguments)
            unavailable = self._validate_availability(bom.components)
            if not unavailable:
                self._attach_distributor_skus(bom.components)
                state.bom = bom
                return state

            messages.append(
                Message(role="assistant", content=f"(submitted BOM with {len(bom.components)} parts)")
            )
            messages.append(
                Message(
                    role="user",
                    content=(
                        "These MPNs are unavailable: "
                        f"{json.dumps(unavailable)}. "
                        "Resubmit `submit_bom` with comparable in-stock alternatives."
                    ),
                )
            )

        raise StageError(f"Could not converge on a buyable BOM in {_MAX_ROUNDS} rounds")

    def _validate_availability(self, components: list[Component]) -> list[str]:
        bad: list[str] = []
        for c in components:
            if not c.mpn:
                continue
            if not self.distributor.lookup_mpn(c.mpn):
                bad.append(c.mpn)
        return bad

    def _attach_distributor_skus(self, components: list[Component]) -> None:
        for c in components:
            if not c.mpn or c.distributor_sku:
                continue
            offers = self.distributor.lookup_mpn(c.mpn)
            if offers:
                c.distributor_sku = offers[0].sku
                if not c.datasheet_url and offers[0].datasheet_url:
                    c.datasheet_url = offers[0].datasheet_url
