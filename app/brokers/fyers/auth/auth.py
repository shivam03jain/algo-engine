from functools import lru_cache
from pathlib import Path

from collections.abc import Mapping

from app.brokers.interfaces.auth import AuthProvider
from app.brokers.fyers.auth.oauth import build_login_url, exchange_auth_code
from app.config import get_settings
from app.core.token_store import TokenStore


@lru_cache
def get_fyers_token_store() -> TokenStore:
    settings = get_settings()
    return TokenStore(Path(settings.fyers_token_file))


class FyersAuthProvider(AuthProvider):
    """
    Fyers OAuth login via official v3 HTTP endpoints.

    Flow:
      1. GET /auth/login/fyers       -> redirect to Fyers login
      2. User approves               -> Fyers redirects with auth_code
      3. GET /auth/callback/fyers    -> exchange code, save token
      4. GET /auth/status/fyers      -> check if token exists
    """

    def __init__(self) -> None:
        self._settings = get_settings()
        self._token_store = get_fyers_token_store()

    def get_login_url(self) -> str:
        return build_login_url(
            client_id=self._settings.fyers_app_id,
            redirect_uri=self._settings.fyers_redirect_uri,
            state=self._settings.fyers_oauth_state,
        )

    def extract_auth_code(self, query_params: Mapping[str, str]) -> str | None:
        # Fyers sends auth_code; some OAuth providers use code
        return query_params.get("auth_code") or query_params.get("code")

    async def generate_access_token(self, auth_code: str) -> dict:
        token_data = await exchange_auth_code(
            client_id=self._settings.fyers_app_id,
            secret_key=self._settings.fyers_app_secret,
            auth_code=auth_code,
        )

        self._token_store.save(
            {
                "access_token": token_data["access_token"],
                "refresh_token": token_data.get("refresh_token"),
            }
        )
        return token_data

    @property
    def authenticated(self) -> bool:
        return self._token_store.access_token is not None

    async def logout(self) -> None:
        self._token_store.clear()

    def get_access_token(self) -> str | None:
        """For market feed and order modules (not part of AuthProvider ABC)."""
        return self._token_store.access_token
