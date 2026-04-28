"""Stage 7 — Gerber generation.

NOT IMPLEMENTED in v0.1.0. Will call the EDA backend's manufacturing-export
hook to produce Gerbers, drill files, and a pick-and-place CSV under the
artifact dir.
"""

from __future__ import annotations

from pcb_designer.models import PipelineState
from pcb_designer.pipeline.base import Stage, StageError


class GerberStage(Stage):
    name = "gerber"

    def run(self, state: PipelineState) -> PipelineState:
        if state.layout is None:
            raise StageError("GerberStage requires `state.layout`")
        return state
