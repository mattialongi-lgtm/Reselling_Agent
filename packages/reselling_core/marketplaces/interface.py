from __future__ import annotations

from typing import Protocol

from reselling_core.domain.schemas import NormalizedListing


class MarketplaceAdapter(Protocol):
    marketplace: str

    async def search(self, query: str, limit: int = 50, offset: int = 0) -> list[NormalizedListing]:
        ...

