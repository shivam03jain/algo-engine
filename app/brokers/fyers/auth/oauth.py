import hashlib
from urllib.parse import urlencode
from app.config import settings

import httpx

from app.brokers.exceptions import BrokerAuthError

def build_app_id_hash(client_id: str, secret_key: str) -> str:
    """SHA-256 of `{client_id}:{secret_key}` required by Fyers token API."""
    return hashlib.sha256(f"{client_id}:{secret_key}".encode()).hexdigest()


def build_login_url(client_id: str, redirect_uri: str, state: str) -> str:
    """Build the browser URL that starts the Fyers OAuth login flow."""
    params = urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "state": state,
        }
    )
    return f"{settings.fyers_generate_authcode_url}?{params}"


async def exchange_auth_code(
    client_id: str,
    secret_key: str,
    auth_code: str,
) -> dict:
    """Exchange a one-time auth_code from the OAuth callback for an access token."""
    payload = {
        "grant_type": "authorization_code",
        "appIdHash": build_app_id_hash(client_id, secret_key),
        "code": auth_code,
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.fyers_validate_authcode_url,
            json=payload,
            timeout=30.0,
        )

    try:
        data = response.json()
    except ValueError as exc:
        raise BrokerAuthError(
            f"Invalid response from Fyers (HTTP {response.status_code})"
        ) from exc

    if response.status_code != 200 or data.get("s") == "error":
        message = data.get("message") or data.get("description") or response.text
        raise BrokerAuthError(f"Token exchange failed: {message}")

    access_token = data.get("access_token")
    if not access_token:
        raise BrokerAuthError("Token exchange succeeded but no access_token in response")

    return data
