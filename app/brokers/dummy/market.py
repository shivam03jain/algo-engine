import asyncio
import random
from collections.abc import Iterable

from loguru import logger

from app.brokers.interfaces.market import MarketDataProvider, TickCallback
from app.domain.tick import Tick


class DummyMarketDataProvider(MarketDataProvider):
    """
    Simulates a live feed with random-walk ticks.

    Supports mass registration (full symbol universe) while only emitting
    ticks for a limited active set — mirrors real broker WS limits.
    """

    def __init__(
        self,
        tick_interval_seconds: float = 1.0,
        max_tick_symbols: int = 0,
    ) -> None:
        self._tick_interval = tick_interval_seconds
        self._max_tick_symbols = max_tick_symbols
        self._callbacks: list[TickCallback] = []
        self._registered_symbols: set[str] = set()
        self._emit_symbols: set[str] = set()
        self._prices: dict[str, float] = {}
        self._connected = False
        self._task: asyncio.Task | None = None

    async def connect(self) -> None:
        self._connected = True
        logger.info("Dummy market feed connected")

    async def disconnect(self) -> None:
        self._connected = False
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        self._task = None
        logger.info("Dummy market feed disconnected")

    async def subscribe(self, symbols: Iterable[str]) -> None:
        symbol_list = list(symbols)
        for symbol in symbol_list:
            self._registered_symbols.add(symbol)

        self._rebuild_emit_set(symbol_list)

        if self._emit_symbols and (self._task is None or self._task.done()):
            self._task = asyncio.create_task(self._emit_loop())

        logger.info(
            "Dummy feed registered {} symbols | active tick stream: {}",
            len(self._registered_symbols),
            len(self._emit_symbols),
        )

    def _rebuild_emit_set(self, latest_batch: list[str]) -> None:
        if self._max_tick_symbols <= 0:
            self._emit_symbols = set()
            return

        if not self._emit_symbols:
            chosen = latest_batch[: self._max_tick_symbols]
        else:
            remaining = self._max_tick_symbols - len(self._emit_symbols)
            if remaining > 0:
                chosen = [s for s in latest_batch if s not in self._emit_symbols][
                    :remaining
                ]
            else:
                chosen = []

        for symbol in chosen:
            self._emit_symbols.add(symbol)
            if symbol not in self._prices:
                self._prices[symbol] = random.uniform(100.0, 500.0)

    async def unsubscribe(self, symbols: Iterable[str]) -> None:
        for symbol in symbols:
            self._registered_symbols.discard(symbol)
            self._emit_symbols.discard(symbol)
            self._prices.pop(symbol, None)

    def on_tick(self, callback: TickCallback) -> None:
        self._callbacks.append(callback)

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def subscribed_symbols(self) -> frozenset[str]:
        return frozenset(self._registered_symbols)

    @property
    def active_tick_symbols(self) -> frozenset[str]:
        return frozenset(self._emit_symbols)

    async def _emit_loop(self) -> None:
        while self._connected and self._emit_symbols:
            for symbol in list(self._emit_symbols):
                price = self._prices[symbol]
                price += random.uniform(-1.0, 1.0)
                price = max(price, 1.0)
                self._prices[symbol] = price

                tick = Tick(
                    symbol=symbol,
                    ltp=round(price, 2),
                    volume=random.randint(1, 100),
                )
                for callback in self._callbacks:
                    await callback(tick)

            await asyncio.sleep(self._tick_interval)
