from app.core.symbol_source import SymbolSource
from app.domain.instrument import InstrumentSegment
from app.registry.instrument_registry import InstrumentRegistry


class RegistrySymbolSource(SymbolSource):
    """
    Returns all tradable symbols loaded from the instrument registry.

    This registers the full universe for later selection layers.
    Actual tick emission may still be limited by feed_max_tick_symbols.
    """

    def __init__(
        self,
        registry: InstrumentRegistry,
        segments: list[InstrumentSegment] | None = None,
    ) -> None:
        self._registry = registry
        self._segments = segments

    def get_symbols(self) -> list[str]:
        return self._registry.get_symbols(self._segments)
