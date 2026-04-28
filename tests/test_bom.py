"""Tests for the BOM stage."""

from __future__ import annotations

import pytest

from pcb_designer.config import Settings
from pcb_designer.distributor.base import Distributor, PartOffer
from pcb_designer.llm.base import StructuredCall
from pcb_designer.models import (
    BoardRequirements,
    PipelineState,
    PowerRail,
    PowerSpec,
)
from pcb_designer.pipeline.bom import BomStage
from pcb_designer.pipeline.base import StageError

from tests.fakes import FakeLLM, tool_call


def _settings() -> Settings:
    return Settings(_env_file=None)  # type: ignore[call-arg]


def _state() -> PipelineState:
    s = PipelineState(user_prompt="anything")
    s.requirements = BoardRequirements(
        title="t",
        summary="s",
        power=PowerSpec(
            input_source="USB-C 5V",
            rails=[PowerRail(name="3V3", voltage_v=3.3)],
        ),
    )
    return s


def _bom_args(*mpns: str) -> dict:
    return {
        "components": [
            {
                "ref_des_prefix": "U",
                "role": "mcu",
                "description": f"part {mpn}",
                "mpn": mpn,
                "manufacturer": "ACME",
            }
            for mpn in mpns
        ]
    }


class _AllowList(Distributor):
    """Distributor that only stocks the MPNs it was constructed with."""

    name = "allowlist"

    def __init__(self, allowed: set[str]) -> None:
        self.allowed = allowed

    def search(self, query: str, *, limit: int = 5) -> list[PartOffer]:
        return []

    def lookup_mpn(self, mpn: str) -> list[PartOffer]:
        if mpn in self.allowed:
            return [
                PartOffer(
                    mpn=mpn,
                    manufacturer="ACME",
                    distributor="allowlist",
                    sku=f"AL-{mpn}",
                    stock=100,
                    unit_price_usd=1.0,
                )
            ]
        return []


def test_bom_stage_accepts_all_in_stock_first_try() -> None:
    fake = FakeLLM(
        [StructuredCall(tool_calls=[tool_call("submit_bom", _bom_args("STM32G030", "MIC5219"))])]
    )
    stage = BomStage(fake, _settings(), distributor=_AllowList({"STM32G030", "MIC5219"}))
    out = stage.run(_state())

    assert out.bom is not None
    assert {c.mpn for c in out.bom.components} == {"STM32G030", "MIC5219"}
    # Distributor SKU was attached.
    assert all(c.distributor_sku and c.distributor_sku.startswith("AL-") for c in out.bom.components)
    assert len(fake.calls) == 1


def test_bom_stage_reprompts_on_unavailable_part() -> None:
    fake = FakeLLM(
        [
            StructuredCall(
                tool_calls=[tool_call("submit_bom", _bom_args("DOES_NOT_EXIST", "STM32G030"))]
            ),
            StructuredCall(
                tool_calls=[tool_call("submit_bom", _bom_args("STM32G030", "MIC5219"))]
            ),
        ]
    )
    stage = BomStage(fake, _settings(), distributor=_AllowList({"STM32G030", "MIC5219"}))
    out = stage.run(_state())

    assert out.bom is not None
    assert {c.mpn for c in out.bom.components} == {"STM32G030", "MIC5219"}
    assert len(fake.calls) == 2
    # The follow-up prompt mentioned the bad MPN.
    second_user_msg = fake.calls[1]["messages"][-1].content
    assert "DOES_NOT_EXIST" in second_user_msg


def test_bom_stage_raises_when_no_requirements() -> None:
    fake = FakeLLM([])
    with pytest.raises(StageError):
        BomStage(fake, _settings()).run(PipelineState(user_prompt="x"))


def test_bom_stage_gives_up_after_max_rounds() -> None:
    fake = FakeLLM(
        [
            StructuredCall(tool_calls=[tool_call("submit_bom", _bom_args("BAD"))])
            for _ in range(10)
        ]
    )
    stage = BomStage(fake, _settings(), distributor=_AllowList(set()))
    with pytest.raises(StageError):
        stage.run(_state())
