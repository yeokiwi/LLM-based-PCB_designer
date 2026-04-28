"""Altium adapter (planned).

NOT IMPLEMENTED. Will drive Altium via its scripting API (DelphiScript or
the COM interface from a Windows host).
"""

from __future__ import annotations

from pathlib import Path

from pcb_designer.eda.base import EdaBackend
from pcb_designer.models import (
    BillOfMaterials,
    Footprint,
    GerberBundle,
    Layout,
    Schematic,
)


class AltiumBackend(EdaBackend):
    name = "altium"

    def create_project(self, project_name: str, project_dir: Path) -> Path:
        raise NotImplementedError("AltiumBackend not yet implemented")

    def write_footprint(self, project_dir: Path, fp: Footprint) -> Path:
        raise NotImplementedError("AltiumBackend not yet implemented")

    def import_netlist(
        self, project_dir: Path, bom: BillOfMaterials, schematic: Schematic
    ) -> Path:
        raise NotImplementedError("AltiumBackend not yet implemented")

    def place_and_route(self, project_dir: Path) -> Layout:
        raise NotImplementedError("AltiumBackend not yet implemented")

    def export_gerbers(self, project_dir: Path, layout: Layout) -> GerberBundle:
        raise NotImplementedError("AltiumBackend not yet implemented")
