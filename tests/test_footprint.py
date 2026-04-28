"""Tests for the footprint stage."""

from __future__ import annotations

import pytest

from pcb_designer.config import Settings
from pcb_designer.llm.base import StructuredCall
from pcb_designer.models import (
    BillOfMaterials,
    Component,
    ComponentRole,
    PipelineState,
)
from pcb_designer.pipeline.footprint import FootprintStage
from pcb_designer.pipeline.base import StageError

from tests.fakes import FakeLLM, tool_call


def _settings() -> Settings:
    return Settings(_env_file=None)  # type: ignore[call-arg]


def _state(mpns: list[str]) -> PipelineState:
    s = PipelineState(user_prompt="x")
    s.bom = BillOfMaterials(
        components=[
            Component(
                ref_des_prefix="U",
                role=ComponentRole.OTHER,
                description=f"d{m}",
                mpn=m,
            )
            for m in mpns
        ]
    )
    return s


def _assignments(*pairs: tuple[str, str]) -> dict:
    return {
        "assignments": [
            {"mpn": mpn, "footprint": fp, "confidence": "high"} for mpn, fp in pairs
        ]
    }


def test_footprint_stage_assigns_all() -> None:
    fake = FakeLLM(
        [
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "assign_footprints",
                        _assignments(
                            ("STM32G030", "Package_QFP:LQFP-48_7x7mm_P0.5mm"),
                            ("R0603", "Resistor_SMD:R_0603_1608Metric"),
                        ),
                    )
                ]
            )
        ]
    )
    out = FootprintStage(fake, _settings()).run(_state(["STM32G030", "R0603"]))

    by_mpn = {f.component_mpn: f.name for f in out.footprints}
    assert by_mpn == {
        "STM32G030": "Package_QFP:LQFP-48_7x7mm_P0.5mm",
        "R0603": "Resistor_SMD:R_0603_1608Metric",
    }


def test_footprint_stage_reprompts_on_missing_assignment() -> None:
    fake = FakeLLM(
        [
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "assign_footprints",
                        _assignments(("STM32G030", "Package_QFP:LQFP-48_7x7mm_P0.5mm")),
                    )
                ]
            ),
            StructuredCall(
                tool_calls=[
                    tool_call(
                        "assign_footprints",
                        _assignments(
                            ("STM32G030", "Package_QFP:LQFP-48_7x7mm_P0.5mm"),
                            ("R0603", "Resistor_SMD:R_0603_1608Metric"),
                        ),
                    )
                ]
            ),
        ]
    )
    out = FootprintStage(fake, _settings()).run(_state(["STM32G030", "R0603"]))
    assert len(out.footprints) == 2
    assert "R0603" in fake.calls[1]["messages"][-1].content


def test_footprint_stage_requires_bom() -> None:
    with pytest.raises(StageError):
        FootprintStage(FakeLLM([]), _settings()).run(PipelineState(user_prompt="x"))


def test_footprint_stage_no_op_on_empty_bom() -> None:
    s = PipelineState(user_prompt="x")
    s.bom = BillOfMaterials(components=[])
    out = FootprintStage(FakeLLM([]), _settings()).run(s)
    assert out.footprints == []
