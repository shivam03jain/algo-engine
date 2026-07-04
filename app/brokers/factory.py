from app.brokers.interfaces.auth import AuthProvider
from app.brokers.interfaces.market import MarketDataProvider
from app.brokers.fyers.auth import FyersAuthProvider
from app.brokers.dummy.market import DummyMarketDataProvider
from app.brokers.fyers.market import FyersMarketDataProvider
from app.config import get_settings

# Maps URL broker name → AuthProvider class
_AUTH_PROVIDERS: dict[str, type[AuthProvider]] = {
    "fyers": FyersAuthProvider,
}


def get_auth_provider(broker: str) -> AuthProvider:
    """
    Return an AuthProvider instance for the given broker.

    The broker name comes from the URL path (e.g. /auth/login/fyers).
    We normalize to lowercase so 'Fyers' and 'fyers' both work.
    """
    provider_cls = _AUTH_PROVIDERS.get(broker.lower())
    if provider_cls is None:
        supported = ", ".join(sorted(_AUTH_PROVIDERS))
        raise ValueError(f"Unknown broker '{broker}'. Supported: {supported}")
    return provider_cls()


def get_market_provider(broker: str) -> MarketDataProvider:
    settings = get_settings()
    broker = broker.lower()

    if broker == "dummy":
        return DummyMarketDataProvider(
            tick_interval_seconds=settings.feed_tick_interval_seconds,
            max_tick_symbols=settings.feed_max_tick_symbols,
        )

    if broker == "fyers":
        return FyersMarketDataProvider(
            max_ws_symbols=settings.feed_max_tick_symbols,
        )

    raise ValueError(f"Unknown market broker '{broker}'. Supported: dummy, fyers")
