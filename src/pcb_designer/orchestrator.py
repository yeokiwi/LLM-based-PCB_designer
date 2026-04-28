"""Top-level orchestrator that chains pipeline stages."""

from __future__ import annotations

from collections.abc import Iterable

from pcb_designer.config import Settings, load_settings
from pcb_designer.distributor.base import Distributor
from pcb_designer.distributor.stub import StubDistributor
from pcb_designer.llm import build_provider
from pcb_designer.llm.base import LLMProvider
from pcb_designer.models import PipelineState
from pcb_designer.pipeline import (
    BomStage,
    DatasheetStage,
    FootprintStage,
    GerberStage,
    LayoutStage,
    RequirementsStage,
    SchematicStage,
    Stage,
)


def default_stages(
    llm: LLMProvider, settings: Settings, distributor: Distributor
) -> list[Stage]:
    return [
        RequirementsStage(llm, settings),
        BomStage(llm, settings, distributor=distributor),
        DatasheetStage(llm, settings),
        FootprintStage(llm, settings),
        SchematicStage(llm, settings),
        LayoutStage(llm, settings),
        GerberStage(llm, settings),
    ]


class Orchestrator:
    def __init__(
        self,
        settings: Settings | None = None,
        llm: LLMProvider | None = None,
        distributor: Distributor | None = None,
        stages: Iterable[Stage] | None = None,
    ) -> None:
        self.settings = settings or load_settings()
        self.settings.ensure_artifact_dir()
        self.llm = llm or build_provider(self.settings)
        self.distributor = distributor or StubDistributor()
        self.stages: list[Stage] = (
            list(stages)
            if stages
            else default_stages(self.llm, self.settings, self.distributor)
        )

    def run(self, prompt: str, *, stop_after: str | None = None) -> PipelineState:
        state = PipelineState(user_prompt=prompt)
        for stage in self.stages:
            state = stage.run(state)
            if stop_after is not None and stage.name == stop_after:
                break
        return state
