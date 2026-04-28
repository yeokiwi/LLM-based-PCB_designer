"""Stage 3 — datasheet retrieval.

NOT IMPLEMENTED in v0.1.0. Will fetch datasheet PDFs per BOM line, cache
them under the artifact dir, and attach the local path to each component.
Vision-capable models will then extract pinouts and recommended footprints.
"""

from __future__ import annotations

from pcb_designer.models import PipelineState
from pcb_designer.pipeline.base import Stage, StageError


class DatasheetStage(Stage):
    name = "datasheet"

    def run(self, state: PipelineState) -> PipelineState:
        if state.bom is None:
            raise StageError("DatasheetStage requires `state.bom`")
        return state
