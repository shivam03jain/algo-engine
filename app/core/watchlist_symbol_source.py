from app.core.symbol_source import SymbolSource
from app.registry.watchlist_builder import WatchlistBuilder


class WatchlistSymbolSource(SymbolSource):
    """Returns the resolved Nifty 500 + BSE 200 watchlist symbols."""

    def __init__(self, builder: WatchlistBuilder) -> None:
        self._builder = builder

    def get_symbols(self) -> list[str]:
        return self._builder.symbols
