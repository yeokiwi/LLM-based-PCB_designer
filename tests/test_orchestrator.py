"""End-to-end orchestrator wiring test (stages 1-5)."""

from __future__ import annotations

from pcb_designer.config import Settings
from pcb_designer.distributor.stub import StubDistributor
from pcb_designer.llm.base import StructuredCall
from pcb_designer.orchestrator import Orchestrator, default_stages
from pcb_designer.pipeline import (
    BomStage,
    DatasheetStage,
    FootprintStage,
    RequirementsStage,
    SchematicStage,
)

from tests.fakes import FakeLLM, tool_call


def _settings(tmp_path) -> Settings:
    return Settings(_env_file=None, artifact_dir=tmp_path)  # type: ignore[call-arg]


def test_orchestrator_runs_stages_one_through_five(tmp_path) -> None:
    fake = FakeLLM(
        [
            # 1. requirements
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "submit_requirements",
                        {
                            "title": "Blink",
                            "summary": "USB blinker",
                            "power": {
                                "input_source": "USB-C 5V",
                                "rails": [
                                    {"name": "3V3", "voltage_v": 3.3, "max_current_a": 0.1}
                                ],
                            },
                            "interfaces": [],
                            "functional_blocks": [],
                            "mechanical": {},
                            "environmental": {},
                            "target_layer_count": 2,
                            "notes": [],
                        },
                    )
                ]
            ),
            # 2. bom
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "submit_bom",
                        {
                            "components": [
                                {
                                    "ref_des_prefix": "U",
                                    "role": "mcu",
                                    "description": "MCU",
                                    "mpn": "STM32G030",
                                },
                                {
                                    "ref_des_prefix": "C",
                                    "role": "passive",
                                    "description": "0.1uF",
                                    "mpn": "C0603",
                                },
                            ]
                        },
                    )
                ]
            ),
            # 3. datasheet — no LLM call expected, but harmless to leave one extra
            # 4. footprint
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "assign_footprints",
                        {
                            "assignments": [
                                {
                                    "mpn": "STM32G030",
                                    "footprint": "Package_QFP:LQFP-48_7x7mm_P0.5mm",
                                },
                                {
                                    "mpn": "C0603",
                                    "footprint": "Capacitor_SMD:C_0603_1608Metric",
                                },
                            ]
                        },
                    )
                ]
            ),
            # 5. schematic
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "submit_netlist",
                        {
                            "nets": [
                                {"name": "3V3", "pins": ["U1.1", "C1.1"]},
                                {"name": "GND", "pins": ["U1.2", "C1.2"]},
                            ]
                        },
                    )
                ]
            ),
        ]
    )
    settings = _settings(tmp_path)
    distributor = StubDistributor()
    stages = [
        s
        for s in default_stages(fake, settings, distributor)
        if isinstance(s, (RequirementsStage, BomStage, DatasheetStage, FootprintStage, SchematicStage))
    ]
    orch = Orchestrator(settings=settings, llm=fake, distributor=distributor, stages=stages)

    state = orch.run("USB-C blinker", stop_after="schematic")

    assert state.requirements is not None
    assert state.bom is not None and len(state.bom.components) == 2
    assert len(state.footprints) == 2
    assert state.schematic is not None and len(state.schematic.netlist) == 2
    assert [c.ref_des for c in state.bom.components] == ["U1", "C1"]
