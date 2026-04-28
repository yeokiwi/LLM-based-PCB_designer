"""Stage 3 — datasheet retrieval.

Downloads each component's ``datasheet_url`` to ``artifact_dir/datasheets``,
content-addressed by URL hash so re-runs hit the cache. Components without
a URL are left untouched. Failures on individual parts are logged but do
not abort the stage; downstream stages can still proceed without a PDF.
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Protocol
from urllib.parse import urlparse

import httpx

from pcb_designer.config import Settings
from pcb_designer.llm.base import LLMProvider
from pcb_designer.models import PipelineState
from pcb_designer.pipeline.base import Stage, StageError

log = logging.getLogger(__name__)


class _Fetcher(Protocol):
    def get(self, url: str, *, follow_redirects: bool = True) -> httpx.Response: ...


class DatasheetStage(Stage):
    name = "datasheet"

    def __init__(
        self,
        llm: LLMProvider,
        settings: Settings,
        client: _Fetcher | None = None,
    ) -> None:
        super().__init__(llm, settings)
        self._client = client or httpx.Client(timeout=30.0)

    def run(self, state: PipelineState) -> PipelineState:
        if state.bom is None:
            raise StageError("DatasheetStage requires `state.bom`")

        cache_dir = self.settings.ensure_artifact_dir() / "datasheets"
        cache_dir.mkdir(parents=True, exist_ok=True)

        for component in state.bom.components:
            url = component.datasheet_url
            if not url:
                continue
            try:
                local_path = self._fetch(url, cache_dir)
            except Exception as exc:  # noqa: BLE001
                log.warning("datasheet fetch failed for %s (%s): %s", component.mpn, url, exc)
                continue
            # Replace the URL with the local path so downstream stages can
            # read the bytes without going back over the network.
            component.datasheet_url = str(local_path)
        return state

    def _fetch(self, url: str, cache_dir: Path) -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
        suffix = Path(urlparse(url).path).suffix or ".pdf"
        target = cache_dir / f"{digest}{suffix}"
        if target.exists() and target.stat().st_size > 0:
            return target
        resp = self._client.get(url, follow_redirects=True)
        resp.raise_for_status()
        target.write_bytes(resp.content)
        return target
