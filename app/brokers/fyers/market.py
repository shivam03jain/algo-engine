import asyncio
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from fyers_apiv3.FyersWebsocket import data_ws
from loguru import logger

from app.brokers.exceptions import BrokerMarketError
from app.brokers.fyers.auth.auth import get_fyers_token_store
from app.brokers.interfaces.market import MarketDataProvider, TickCallback
from app.config import get_settings
from app.domain.tick import Tick


class FyersMarketDataProvider(MarketDataProvider):
    """
    Live market data from Fyers WebSocket.

    Symbol master files (registry) and live ticks (this class) are separate:
    - Registry downloads the full universe from Fyers public JSON files.
    - WebSocket streams ticks only for a limited active set (Fyers cap ~5000).
    """

    def __init__(self, max_ws_symbols: int = 50) -> None:
        self._settings = get_settings()
        self._max_ws_symbols = max_ws_symbols
        self._callbacks: list[TickCallback] = []
        self._registered_symbols: set[str] = set()
        self._ws_symbols: set[str] = set()
        self._connected = False
        self._ws: data_ws.FyersDataSocket | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    async def connect(self) -> None:
        access_token = get_fyers_token_store().access_token
        if not access_token:
            logger.warning(
                "Fyers access token missing — symbol registry works, but no live ticks. "
                "Login at /auth/login/fyers"
            )
            return

        self._loop = asyncio.get_running_loop()
        full_token = f"{self._settings.fyers_app_id}:{access_token}"

        log_dir = Path(self._settings.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)

        self._ws = data_ws.FyersDataSocket(
            access_token=full_token,
            log_path=str(log_dir),
            reconnect=True,
            on_message=self._on_ws_message,
            on_error=self._on_ws_error,
            on_connect=self._on_ws_connect,
            on_close=self._on_ws_close,
        )

        await asyncio.to_thread(self._ws.connect)
        self._connected = True
        logger.info("Fyers market feed connected")

    async def disconnect(self) -> None:
        if self._ws is not None:
            await asyncio.to_thread(self._ws.close_connection)
        self._ws = None
        self._connected = False
        self._ws_symbols = set()
        logger.info("Fyers market feed disconnected")

    async def subscribe(self, symbols: Iterable[str]) -> None:
        symbol_list = list(symbols)
        for symbol in symbol_list:
            self._registered_symbols.add(symbol)

        if self._max_ws_symbols <= 0:
            logger.info(
                "Fyers feed registered {} symbols | WebSocket active: 0 (selection/filter step)",
                len(self._registered_symbols),
            )
            return

        ws_batch = symbol_list[: self._max_ws_symbols]
        if not ws_batch:
            return

        if self._ws is None:
            logger.debug(
                "Skipping Fyers WebSocket subscribe for {} symbols (not connected)",
                len(ws_batch),
            )
            return

        await asyncio.to_thread(self._ws.subscribe, ws_batch)
        self._ws_symbols.update(ws_batch)
        logger.info(
            "Fyers feed registered {} symbols | live tick stream: {} symbol(s)",
            len(self._registered_symbols),
            len(self._ws_symbols),
        )

    async def unsubscribe(self, symbols: Iterable[str]) -> None:
        symbol_list = list(symbols)
        for symbol in symbol_list:
            self._registered_symbols.discard(symbol)
            self._ws_symbols.discard(symbol)

        if self._ws is not None and symbol_list:
            await asyncio.to_thread(self._ws.unsubscribe, symbol_list)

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
        return frozenset(self._ws_symbols)

    def _on_ws_message(self, message: object) -> None:
        if not isinstance(message, dict):
            return

        symbol = message.get("symbol")
        ltp = message.get("ltp")
        if not symbol or ltp is None:
            return

        tick = Tick(
            symbol=str(symbol),
            ltp=float(ltp),
            volume=int(message.get("vol_traded_today") or 0),
            timestamp=datetime.utcnow(),
        )

        if self._loop is None:
            return

        for callback in self._callbacks:
            asyncio.run_coroutine_threadsafe(callback(tick), self._loop)

    def _on_ws_error(self, message: object) -> None:
        logger.error("Fyers WebSocket error: {}", message)

    def _on_ws_connect(self) -> None:
        logger.info("Fyers WebSocket session ready")

    def _on_ws_close(self, message: object | None = None) -> None:
        logger.warning("Fyers WebSocket closed: {}", message)
