from loguru import logger

from app.brokers.interfaces.market import MarketDataProvider
from app.core.event_bus import EventBus
from app.core.symbol_source import SymbolSource
from app.domain.tick import Tick
from app.engine.algo_engine import AlgoEngine
from app.engine.candle_builder import CandleBuilder
from app.engine.indicator_engine import IndicatorEngine


class FeedPipeline:
    """
    Wires market feed -> indicators -> algo engine.

    CandleBuilder runs in parallel: ticks are aggregated into OHLCV bars
    for future candle-based indicators (not used by SMA-on-ticks yet).
    """

    def __init__(
        self,
        market_provider: MarketDataProvider,
        symbol_source: SymbolSource,
        indicator_engine: IndicatorEngine,
        algo_engine: AlgoEngine,
        bus: EventBus,
        candle_interval_seconds: int = 60,
    ) -> None:
        self._market = market_provider
        self._symbol_source = symbol_source
        self._indicator_engine = indicator_engine
        self._algo_engine = algo_engine
        self._bus = bus
        self._candle_builder = CandleBuilder(interval_seconds=candle_interval_seconds)

    async def start(self) -> None:
        self._market.on_tick(self._handle_tick)
        await self._market.connect()
        symbols = self._symbol_source.get_symbols()
        await self._market.subscribe(symbols)
        logger.info(
            "Feed pipeline started | registered {} symbols for tracking",
            len(symbols),
        )

    async def stop(self) -> None:
        await self._market.disconnect()
        logger.info("Feed pipeline stopped")

    @property
    def market(self) -> MarketDataProvider:
        return self._market

    @property
    def algo_engine(self) -> AlgoEngine:
        return self._algo_engine

    async def _handle_tick(self, tick: Tick) -> None:
        await self._bus.publish("ticks", tick)

        completed_candle = self._candle_builder.update(tick)
        if completed_candle is not None:
            logger.debug(
                "Candle closed | {} O={} H={} L={} C={} V={}",
                completed_candle.symbol,
                completed_candle.open,
                completed_candle.high,
                completed_candle.low,
                completed_candle.close,
                completed_candle.volume,
            )

        enriched = await self._indicator_engine.on_tick(tick)
        await self._bus.publish("enriched", enriched)
        await self._algo_engine.on_enriched_tick(enriched)
