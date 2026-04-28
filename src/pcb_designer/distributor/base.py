"""Distributor interface (Octopart, Digi-Key, Mouser).

NOT IMPLEMENTED beyond the stub. The interface lets the BOM stage ask
"is this MPN buyable, what's the unit price, what's stock?" without caring
which API answers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class PartOffer:
    mpn: str
    manufacturer: str
    distributor: str
    sku: str
    stock: int
    unit_price_usd: float
    datasheet_url: str | None = None


class Distributor(ABC):
    name: str = "base"

    @abstractmethod
    def search(self, query: str, *, limit: int = 5) -> list[PartOffer]:
        """Free-text search (e.g. 'STM32G0 64-pin LQFP')."""

    @abstractmethod
    def lookup_mpn(self, mpn: str) -> list[PartOffer]:
        """Return offers for an exact MPN."""
