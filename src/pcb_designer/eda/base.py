"""EDA backend interface.

Each tool (KiCad, Altium, Cadence) implements this so the pipeline can be
retargeted without rewriting stages. Methods are intentionally narrow: the
pipeline owns the data, the backend just persists/loads/runs CAD operations.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from pcb_designer.models import (
    BillOfMaterials,
    Footprint,
    GerberBundle,
    Layout,
    Schematic,
)


class EdaBackend(ABC):
    name: str = "base"

    @abstractmethod
    def create_project(self, project_name: str, project_dir: Path) -> Path:
        """Create an empty project on disk and return its root."""

    @abstractmethod
    def write_footprint(self, project_dir: Path, fp: Footprint) -> Path:
        """Persist a footprint into the project's library."""

    @abstractmethod
    def import_netlist(
        self, project_dir: Path, bom: BillOfMaterials, schematic: Schematic
    ) -> Path:
        """Import a netlist into the project, return path to the schematic file."""

    @abstractmethod
    def place_and_route(self, project_dir: Path) -> Layout:
        """Run placement + routing and return the resulting Layout."""

    @abstractmethod
    def export_gerbers(self, project_dir: Path, layout: Layout) -> GerberBundle:
        """Generate Gerber + drill files."""
