from fastapi import HTTPException

from app.brokers.factory import get_auth_provider as _get_auth_provider
from app.brokers.interfaces.auth import AuthProvider


def get_auth_provider(broker: str) -> AuthProvider:
    """
    FastAPI dependency: resolves broker name from the URL path
    into the correct AuthProvider instance.

    If someone hits /auth/login/unknown-broker, we return 404
    instead of crashing with an unhandled ValueError.
    """
    try:
        return _get_auth_provider(broker)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
