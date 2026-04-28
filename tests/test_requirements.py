"""Tests for the requirements-parsing stage."""

from __future__ import annotations

import pytest

from pcb_designer.config import Settings
from pcb_designer.llm.base import StructuredCall
from pcb_designer.models import PipelineState
from pcb_designer.pipeline.requirements import RequirementsStage
from pcb_designer.pipeline.base import StageError

from tests.fakes import FakeLLM, tool_call


def _settings() -> Settings:
    return Settings(_env_file=None)  # type: ignore[call-arg]


def _valid_args() -> dict:
    return {
        "title": "USB-C LED blinker",
        "summary": "Tiny dev board: USB-C in, STM32G0 driving an LED.",
        "functional_blocks": [
            {"name": "USB-C input", "purpose": "5V power and reset"},
            {"name": "MCU", "purpose": "Blink the LED"},
        ],
        "power": {
            "input_source": "USB-C 5V",
            "rails": [{"name": "3V3", "voltage_v": 3.3, "max_current_a": 0.2}],
        },
        "interfaces": [{"kind": "USB-C", "count": 1, "notes": "power only"}],
        "mechanical": {
            "max_width_mm": 25.0,
            "max_height_mm": 25.0,
            "mounting_holes": 2,
        },
        "environmental": {"temp_min_c": 0, "temp_max_c": 70},
        "target_layer_count": 2,
        "target_unit_cost_usd": 5.0,
        "notes": ["Assumed no battery."],
    }


def test_requirements_stage_parses_tool_call() -> None:
    fake = FakeLLM(
        [StructuredCall(text="", tool_calls=[tool_call("submit_requirements", _valid_args())])]
    )
    state = PipelineState(user_prompt="USB-C blinker with an STM32 and a single LED")
    stage = RequirementsStage(fake, _settings())

    out = stage.run(state)

    assert out.requirements is not None
    assert out.requirements.title == "USB-C LED blinker"
    assert out.requirements.power.rails[0].voltage_v == 3.3
    assert len(fake.calls) == 1


def test_requirements_stage_retries_when_llm_only_returns_text() -> None:
    fake = FakeLLM(
        [
            StructuredCall(text="Sure, I'll think about that.", tool_calls=[]),
            StructuredCall(
                text="", tool_calls=[tool_call("submit_requirements", _valid_args())]
            ),
        ]
    )
    state = PipelineState(user_prompt="anything")
    out = RequirementsStage(fake, _settings()).run(state)

    assert out.requirements is not None
    assert len(fake.calls) == 2


def test_requirements_stage_raises_after_max_turns() -> None:
    fake = FakeLLM([StructuredCall(text="no tool", tool_calls=[]) for _ in range(10)])
    state = PipelineState(user_prompt="anything")

    with pytest.raises(StageError):
        RequirementsStage(fake, _settings()).run(state)


def test_tool_schema_has_no_refs() -> None:
    """Tool schemas must be inlined: $ref is not accepted by every provider."""
    from pcb_designer.pipeline.requirements import _pydantic_to_tool_schema
    from pcb_designer.models import BoardRequirements

    schema = _pydantic_to_tool_schema(BoardRequirements)
    assert "$defs" not in schema

    def assert_no_ref(node: object) -> None:
        if isinstance(node, dict):
            assert "$ref" not in node, f"unexpected $ref in {node}"
            for v in node.values():
                assert_no_ref(v)
        elif isinstance(node, list):
            for v in node:
                assert_no_ref(v)

    assert_no_ref(schema)
