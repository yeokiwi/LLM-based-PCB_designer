"""Stage abstract base class."""

from __future__ import annotations

from abc import ABC, abstractmethod

from pcb_designer.config import Settings
from pcb_designer.llm.base import LLMProvider
from pcb_designer.models import PipelineState


class StageError(RuntimeError):
    """Raised when a pipeline stage fails."""


class Stage(ABC):
    name: str = "stage"

    def __init__(self, llm: LLMProvider, settings: Settings) -> None:
        self.llm = llm
        self.settings = settings

    @abstractmethod
    def run(self, state: PipelineState) -> PipelineState:
        """Mutate ``state`` in place (and return it) to advance the pipeline."""
