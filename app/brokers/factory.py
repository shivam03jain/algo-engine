from app.brokers.interfaces.auth import AuthProvider
from app.brokers.fyers.auth import FyersAuthProvider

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
