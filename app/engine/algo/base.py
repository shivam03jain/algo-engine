from abc import ABC, abstractmethod

from app.domain.enriched_tick import EnrichedTick
from app.domain.signal import Signal


class Strategy(ABC):
    """Consumes enriched market data and optionally emits a trading signal."""

    @abstractmethod
    async def on_enriched_tick(self, data: EnrichedTick) -> Signal | None:
        pass
