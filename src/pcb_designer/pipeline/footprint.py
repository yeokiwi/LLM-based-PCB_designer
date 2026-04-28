"""Stage 4 — footprint extraction / generation.

NOT IMPLEMENTED in v0.1.0. Order of attempts:
1. Match against KiCad's standard libraries (preferred).
2. Look up an existing community footprint (Ultra Librarian, SnapEDA, etc.).
3. Synthesize a ``.kicad_mod`` from the datasheet's recommended land pattern,
   using vision-LLM extraction plus a deterministic ``.kicad_mod`` writer.
"""

from __future__ import annotations

from pcb_designer.models import PipelineState
from pcb_designer.pipeline.base import Stage, StageError


class FootprintStage(Stage):
    name = "footprint"

    def run(self, state: PipelineState) -> PipelineState:
        if state.bom is None:
            raise StageError("FootprintStage requires `state.bom`")
        return state
