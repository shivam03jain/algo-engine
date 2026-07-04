from loguru import logger

from app.domain.enriched_tick import EnrichedTick
from app.domain.signal import Signal
from app.engine.algo.base import Strategy


class AlgoEngine:
    """Runs strategies on enriched ticks and collects signals."""

    def __init__(self, strategies: list[Strategy]) -> None:
        self._strategies = strategies
        self.recent_signals: list[Signal] = []
        self._max_signals = 100

    async def on_enriched_tick(self, data: EnrichedTick) -> list[Signal]:
        signals: list[Signal] = []
        for strategy in self._strategies:
            signal = await strategy.on_enriched_tick(data)
            if signal is not None:
                signals.append(signal)
                self._store_signal(signal)
                logger.info(
                    "Signal | {} {} | {}",
                    signal.symbol,
                    signal.action.value,
                    signal.reason,
                )
        return signals

    def _store_signal(self, signal: Signal) -> None:
        self.recent_signals.append(signal)
        if len(self.recent_signals) > self._max_signals:
            self.recent_signals = self.recent_signals[-self._max_signals :]
