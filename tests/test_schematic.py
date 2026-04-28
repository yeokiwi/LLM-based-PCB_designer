"""Tests for the schematic stage."""

from __future__ import annotations

import pytest

from pcb_designer.config import Settings
from pcb_designer.llm.base import StructuredCall
from pcb_designer.models import (
    BillOfMaterials,
    BoardRequirements,
    Component,
    ComponentRole,
    PipelineState,
    PowerRail,
    PowerSpec,
)
from pcb_designer.pipeline.schematic import SchematicStage
from pcb_designer.pipeline.base import StageError

from tests.fakes import FakeLLM, tool_call


def _settings() -> Settings:
    return Settings(_env_file=None)  # type: ignore[call-arg]


def _state() -> PipelineState:
    s = PipelineState(user_prompt="x")
    s.requirements = BoardRequirements(
        title="t",
        summary="s",
        power=PowerSpec(
            input_source="USB-C 5V",
            rails=[PowerRail(name="3V3", voltage_v=3.3)],
        ),
    )
    s.bom = BillOfMaterials(
        components=[
            Component(ref_des_prefix="U", role=ComponentRole.MCU, description="MCU", mpn="STM32"),
            Component(ref_des_prefix="C", role=ComponentRole.PASSIVE, description="cap", mpn="C1u"),
        ]
    )
    return s


def _netlist(*nets: tuple[str, list[str]]) -> dict:
    return {"nets": [{"name": n, "pins": p} for n, p in nets]}


def test_schematic_assigns_refdes_and_validates_netlist() -> None:
    fake = FakeLLM(
        [
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "submit_netlist",
                        _netlist(
                            ("3V3", ["U1.1", "C1.1"]),
                            ("GND", ["U1.2", "C1.2"]),
                        ),
                    )
                ]
            )
        ]
    )
    out = SchematicStage(fake, _settings()).run(_state())

    assert out.schematic is not None
    assert {n.name for n in out.schematic.netlist} == {"3V3", "GND"}
    # Refdes assigned in BOM order, by prefix.
    assert [c.ref_des for c in out.bom.components] == ["U1", "C1"]


def test_schematic_reprompts_on_unknown_refdes() -> None:
    fake = FakeLLM(
        [
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "submit_netlist",
                        _netlist(
                            ("3V3", ["U99.1", "C1.1"]),
                            ("GND", ["U1.2", "C1.2"]),
                        ),
                    )
                ]
            ),
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "submit_netlist",
                        _netlist(
                            ("3V3", ["U1.1", "C1.1"]),
                            ("GND", ["U1.2", "C1.2"]),
                        ),
                    )
                ]
            ),
        ]
    )
    out = SchematicStage(fake, _settings()).run(_state())
    assert out.schematic is not None
    # The retry prompt mentioned the bad refdes.
    assert "U99" in fake.calls[1]["messages"][-1].content


def test_schematic_requires_bom() -> None:
    with pytest.raises(StageError):
        SchematicStage(FakeLLM([]), _settings()).run(PipelineState(user_prompt="x"))
