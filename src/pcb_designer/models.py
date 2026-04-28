"""Pydantic data models that flow between pipeline stages.

These types are the contract between stages: the requirements stage emits
``BoardRequirements``, the BOM stage consumes it and emits ``BillOfMaterials``,
and so on. Keeping the schemas explicit makes each stage independently
testable and lets the LLM emit them as structured tool output.
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field


# ---------- Requirements ----------


class PowerRail(BaseModel):
    name: str
    voltage_v: float
    max_current_a: float | None = None


class PowerSpec(BaseModel):
    input_source: str = Field(description="e.g. 'USB-C 5V', 'Li-ion 3.7V', '12V barrel jack'")
    rails: list[PowerRail] = Field(default_factory=list)


class Interface(BaseModel):
    kind: str = Field(description="e.g. 'USB-C', 'UART', 'I2C', 'SPI', 'Ethernet', 'JTAG'")
    count: int = 1
    notes: str | None = None


class Mechanical(BaseModel):
    max_width_mm: float | None = None
    max_height_mm: float | None = None
    mounting_holes: int = 0
    connector_placement: str | None = None


class Environmental(BaseModel):
    temp_min_c: float | None = None
    temp_max_c: float | None = None
    ip_rating: str | None = None


class FunctionalBlock(BaseModel):
    name: str
    purpose: str


class BoardRequirements(BaseModel):
    title: str
    summary: str
    functional_blocks: list[FunctionalBlock] = Field(default_factory=list)
    power: PowerSpec
    interfaces: list[Interface] = Field(default_factory=list)
    mechanical: Mechanical = Field(default_factory=Mechanical)
    environmental: Environmental = Field(default_factory=Environmental)
    target_layer_count: int = 2
    target_unit_cost_usd: float | None = None
    notes: list[str] = Field(default_factory=list)


# ---------- BOM ----------


class ComponentRole(str, Enum):
    MCU = "mcu"
    POWER = "power"
    PASSIVE = "passive"
    CONNECTOR = "connector"
    SENSOR = "sensor"
    OTHER = "other"


class Component(BaseModel):
    ref_des_prefix: str = Field(description="e.g. 'U', 'R', 'C', 'J'")
    ref_des: str | None = Field(
        default=None,
        description="Full refdes assigned during schematic synthesis (e.g. 'U1').",
    )
    role: ComponentRole
    description: str
    manufacturer: str | None = None
    mpn: str | None = None
    distributor_sku: str | None = None
    datasheet_url: str | None = None
    footprint_hint: str | None = None
    quantity: int = 1


class BillOfMaterials(BaseModel):
    components: list[Component] = Field(default_factory=list)


# ---------- Footprints ----------


class Footprint(BaseModel):
    component_mpn: str
    name: str
    kicad_mod_path: str | None = None
    source: Literal["library", "datasheet-extracted", "generated"] = "library"


# ---------- Schematic / netlist ----------


class Net(BaseModel):
    name: str
    pins: list[str] = Field(default_factory=list, description="'<refdes>.<pin>' identifiers")


class Schematic(BaseModel):
    netlist: list[Net] = Field(default_factory=list)
    kicad_sch_path: str | None = None


# ---------- Layout ----------


class Layout(BaseModel):
    kicad_pcb_path: str
    placed: bool = False
    routed: bool = False


# ---------- Manufacturing ----------


class GerberBundle(BaseModel):
    output_dir: str
    files: list[str] = Field(default_factory=list)


# ---------- Pipeline state ----------


class PipelineState(BaseModel):
    """Carries all artifacts as the pipeline progresses. Stages mutate this."""

    user_prompt: str
    requirements: BoardRequirements | None = None
    bom: BillOfMaterials | None = None
    footprints: list[Footprint] = Field(default_factory=list)
    schematic: Schematic | None = None
    layout: Layout | None = None
    gerbers: GerberBundle | None = None
