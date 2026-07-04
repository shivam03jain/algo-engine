from app.brokers.factory import get_market_provider
from app.config import get_settings
from app.core.event_bus import EventBus
from app.core.registry_symbol_source import RegistrySymbolSource
from app.core.symbol_source import ConfigSymbolSource, SymbolSource
from app.core.watchlist_symbol_source import WatchlistSymbolSource
from app.engine.algo.simple_ma import SimpleMAStrategy
from app.engine.algo_engine import AlgoEngine
from app.engine.indicator_engine import IndicatorEngine
from app.engine.indicators.sma import SMA
from app.engine.pipeline import FeedPipeline
from app.registry.instrument_registry import get_instrument_registry
from app.registry.watchlist_builder import get_watchlist_builder


def build_symbol_source() -> SymbolSource:
    settings = get_settings()
    source = settings.feed_symbol_source.lower()

    if source == "watchlist":
        return WatchlistSymbolSource(builder=get_watchlist_builder())
    if source == "registry":
        return RegistrySymbolSource(registry=get_instrument_registry())
    return ConfigSymbolSource(settings.feed_symbols)


def build_pipeline() -> FeedPipeline:
    settings = get_settings()
    bus = EventBus()

    market = get_market_provider(settings.feed_broker)
    symbol_source = build_symbol_source()
    indicator_engine = IndicatorEngine(
        indicator_factory=lambda: [SMA(period=settings.sma_period)]
    )
    algo_engine = AlgoEngine(
        strategies=[SimpleMAStrategy(sma_key=f"sma_{settings.sma_period}")]
    )

    return FeedPipeline(
        market_provider=market,
        symbol_source=symbol_source,
        indicator_engine=indicator_engine,
        algo_engine=algo_engine,
        bus=bus,
        candle_interval_seconds=settings.candle_interval_seconds,
    )
