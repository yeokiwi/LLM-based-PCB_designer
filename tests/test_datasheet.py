"""Tests for the datasheet stage."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from pcb_designer.config import Settings
from pcb_designer.models import (
    BillOfMaterials,
    Component,
    ComponentRole,
    PipelineState,
)
from pcb_designer.pipeline.datasheet import DatasheetStage
from pcb_designer.pipeline.base import StageError

from tests.fakes import FakeLLM


class _FakeClient:
    def __init__(self, payloads: dict[str, bytes]) -> None:
        self.payloads = payloads
        self.calls: list[str] = []

    def get(self, url: str, *, follow_redirects: bool = True) -> httpx.Response:
        self.calls.append(url)
        body = self.payloads.get(url)
        if body is None:
            req = httpx.Request("GET", url)
            return httpx.Response(404, request=req)
        req = httpx.Request("GET", url)
        return httpx.Response(200, content=body, request=req)


def _settings(tmp_path: Path) -> Settings:
    return Settings(_env_file=None, artifact_dir=tmp_path)  # type: ignore[call-arg]


def _state(*urls: str | None) -> PipelineState:
    s = PipelineState(user_prompt="x")
    s.bom = BillOfMaterials(
        components=[
            Component(
                ref_des_prefix="U",
                role=ComponentRole.MCU,
                description=f"part {i}",
                mpn=f"P{i}",
                datasheet_url=u,
            )
            for i, u in enumerate(urls)
        ]
    )
    return s


def test_datasheet_stage_downloads_and_caches(tmp_path: Path) -> None:
    url = "https://example.com/foo.pdf"
    client = _FakeClient({url: b"%PDF-1.4 stub"})
    stage = DatasheetStage(FakeLLM([]), _settings(tmp_path), client=client)

    state = stage.run(_state(url))
    local = state.bom.components[0].datasheet_url
    assert local is not None
    assert Path(local).exists()
    assert Path(local).read_bytes() == b"%PDF-1.4 stub"
    assert client.calls == [url]


def test_datasheet_stage_skips_components_with_no_url(tmp_path: Path) -> None:
    client = _FakeClient({})
    stage = DatasheetStage(FakeLLM([]), _settings(tmp_path), client=client)
    state = stage.run(_state(None))
    assert state.bom.components[0].datasheet_url is None
    assert client.calls == []


def test_datasheet_stage_swallows_individual_failures(tmp_path: Path) -> None:
    url = "https://example.com/missing.pdf"
    client = _FakeClient({})  # everything 404s
    stage = DatasheetStage(FakeLLM([]), _settings(tmp_path), client=client)
    state = stage.run(_state(url))
    # URL stays as-is when fetch failed; stage did not raise.
    assert state.bom.components[0].datasheet_url == url


def test_datasheet_stage_requires_bom(tmp_path: Path) -> None:
    stage = DatasheetStage(FakeLLM([]), _settings(tmp_path), client=_FakeClient({}))
    with pytest.raises(StageError):
        stage.run(PipelineState(user_prompt="x"))
