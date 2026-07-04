from abc import ABC, abstractmethod


class SymbolSource(ABC):
    """Abstract source for which symbols to subscribe to."""

    @abstractmethod
    def get_symbols(self) -> list[str]:
        pass


class ConfigSymbolSource(SymbolSource):
    """Reads a comma-separated symbol list from config."""

    def __init__(self, symbols_csv: str) -> None:
        self._symbols_csv = symbols_csv

    def get_symbols(self) -> list[str]:
        return [s.strip() for s in self._symbols_csv.split(",") if s.strip()]
