from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable, Iterable

from app.domain.tick import Tick

TickCallback = Callable[[Tick], Awaitable[None]]


class MarketDataProvider(ABC):
    """
    Contract for all market data providers.

    Providers push ticks via registered callbacks (on_tick).
    """

    @abstractmethod
    async def connect(self) -> None:
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        pass

    @abstractmethod
    async def subscribe(self, symbols: Iterable[str]) -> None:
        pass

    @abstractmethod
    async def unsubscribe(self, symbols: Iterable[str]) -> None:
        pass

    @abstractmethod
    def on_tick(self, callback: TickCallback) -> None:
        """Register an async handler for incoming ticks."""
        pass

    @property
    @abstractmethod
    def connected(self) -> bool:
        pass

    @property
    @abstractmethod
    def subscribed_symbols(self) -> frozenset[str]:
        pass
