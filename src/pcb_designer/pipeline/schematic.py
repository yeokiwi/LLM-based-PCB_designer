"""Stage 5 — schematic / netlist synthesis.

NOT IMPLEMENTED in v0.1.0. The plan is to use ``skidl`` as an intermediate
representation: the LLM emits a SKiDL Python script (constrained by component
reference designs from datasheets), we exec it, and SKiDL produces a KiCad
netlist that the EDA backend imports.
"""

from __future__ import annotations

from pcb_designer.models import PipelineState
from pcb_designer.pipeline.base import Stage, StageError


class SchematicStage(Stage):
    name = "schematic"

    def run(self, state: PipelineState) -> PipelineState:
        if state.bom is None:
            raise StageError("SchematicStage requires `state.bom`")
        return state
