"""Stage 2 — requirements to BOM.

NOT IMPLEMENTED in v0.1.0. The plan is to:
1. Ask the LLM (with ``select_components`` tool) for a candidate parts list.
2. Resolve each candidate against a distributor (Octopart / Digi-Key / Mouser).
3. Re-prompt the LLM if any part is unavailable, looping until BOM is solvent.
"""

from __future__ import annotations

from pcb_designer.models import BillOfMaterials, PipelineState
from pcb_designer.pipeline.base import Stage, StageError


class BomStage(Stage):
    name = "bom"

    def run(self, state: PipelineState) -> PipelineState:
        if state.requirements is None:
            raise StageError("BomStage requires `state.requirements`")
        # Placeholder: emit an empty BOM so downstream stages can be wired.
        state.bom = BillOfMaterials(components=[])
        return state
