"""Offline stub distributor for tests and dev runs."""

from __future__ import annotations

from pcb_designer.distributor.base import Distributor, PartOffer


class StubDistributor(Distributor):
    name = "stub"

    def search(self, query: str, *, limit: int = 5) -> list[PartOffer]:
        return []

    def lookup_mpn(self, mpn: str) -> list[PartOffer]:
        return [
            PartOffer(
                mpn=mpn,
                manufacturer="STUB",
                distributor="stub",
                sku=f"STUB-{mpn}",
                stock=999,
                unit_price_usd=0.0,
            )
        ]
