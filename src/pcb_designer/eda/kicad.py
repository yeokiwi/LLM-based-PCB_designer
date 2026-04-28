"""KiCad 8 backend (first-class target).

NOT IMPLEMENTED in v0.1.0. Implementation plan:
- ``create_project`` writes a minimal ``.kicad_pro`` + ``.kicad_pcb`` skeleton.
- ``write_footprint`` drops a ``.kicad_mod`` into a project-local ``.pretty`` lib.
- ``import_netlist`` runs ``kicad-cli sch import-netlist`` (or a SKiDL bridge).
- ``place_and_route`` uses ``pcbnew`` Python bindings for placement, then
  exports DSN and shells out to Freerouting for routing.
- ``export_gerbers`` invokes ``kicad-cli pcb export gerbers``.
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


class KiCadBackend(EdaBackend):
    name = "kicad"

    def create_project(self, project_name: str, project_dir: Path) -> Path:
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    def write_footprint(self, project_dir: Path, fp: Footprint) -> Path:
        raise NotImplementedError("KiCadBackend.write_footprint not yet implemented")

    def import_netlist(
        self, project_dir: Path, bom: BillOfMaterials, schematic: Schematic
    ) -> Path:
        raise NotImplementedError("KiCadBackend.import_netlist not yet implemented")

    def place_and_route(self, project_dir: Path) -> Layout:
        raise NotImplementedError("KiCadBackend.place_and_route not yet implemented")

    def export_gerbers(self, project_dir: Path, layout: Layout) -> GerberBundle:
        raise NotImplementedError("KiCadBackend.export_gerbers not yet implemented")
