from collections.abc import Callable

from app.domain.enriched_tick import EnrichedTick
from app.domain.tick import Tick
from app.engine.indicators.base import Indicator

IndicatorFactory = Callable[[], list[Indicator]]


class IndicatorEngine:
    """Maintains per-symbol indicator state and produces EnrichedTick."""

    def __init__(self, indicator_factory: IndicatorFactory) -> None:
        self._indicator_factory = indicator_factory
        self._symbol_indicators: dict[str, list[Indicator]] = {}

    def _get_indicators(self, symbol: str) -> list[Indicator]:
        if symbol not in self._symbol_indicators:
            self._symbol_indicators[symbol] = self._indicator_factory()
        return self._symbol_indicators[symbol]

    async def on_tick(self, tick: Tick) -> EnrichedTick:
        values: dict[str, float] = {}
        for indicator in self._get_indicators(tick.symbol):
            value = indicator.update(tick)
            if value is not None:
                values[indicator.name] = value
        return EnrichedTick(tick=tick, indicators=values)
