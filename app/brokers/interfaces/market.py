from abc import ABC, abstractmethod
from typing import Iterable


class MarketDataProvider(ABC):
    """
    Contract for all market data providers.
    """

    @abstractmethod
    async def connect(self) -> None:
        """Establish a connection to the market data service."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the market data service."""
        pass

    @abstractmethod
    async def subscribe(self, symbols: Iterable[str]) -> None:
        """Subscribe to one or more symbols."""
        pass

    @abstractmethod
    async def unsubscribe(self, symbols: Iterable[str]) -> None:
        """Unsubscribe from one or more symbols."""
        pass

    @abstractmethod
    @property
    def connected(self) -> bool:
        """Return connection status."""
        pass