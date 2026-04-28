"""Stage 6 — placement and routing.

NOT IMPLEMENTED in v0.1.0. The plan is to delegate to the configured EDA
backend (KiCad first-class, others adapter-based). KiCad placement uses
``pcbnew`` Python bindings; routing dispatches to Freerouting via the
exported DSN file.
"""

from __future__ import annotations

from pcb_designer.models import PipelineState
from pcb_designer.pipeline.base import Stage, StageError


class LayoutStage(Stage):
    name = "layout"

    def run(self, state: PipelineState) -> PipelineState:
        if state.schematic is None:
            raise StageError("LayoutStage requires `state.schematic`")
        return state
