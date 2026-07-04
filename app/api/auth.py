from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.api.dependencies import get_auth_provider
from app.brokers.exceptions import BrokerAuthError
from app.brokers.interfaces.auth import AuthProvider

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/login/{broker}")
async def login(auth_provider: AuthProvider = Depends(get_auth_provider)):
    """Step 1: redirect browser to the broker's login page."""
    login_url = auth_provider.get_login_url()
    return RedirectResponse(url=login_url)


@router.get("/callback/{broker}")
async def callback(
    request: Request,
    auth_provider: AuthProvider = Depends(get_auth_provider),
):
    """Step 2: broker redirects here; exchange authorization code for access token."""
    auth_code = auth_provider.extract_auth_code(request.query_params)
    if not auth_code:
        raise HTTPException(
            status_code=400,
            detail="Missing authorization code in callback query parameters.",
        )

    try:
        await auth_provider.generate_access_token(auth_code)
    except BrokerAuthError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "status": "authenticated",
        "message": "Login successful. Access token saved.",
    }


@router.get("/logout/{broker}")
async def logout(auth_provider: AuthProvider = Depends(get_auth_provider)):
    """Clear stored tokens for this broker."""
    await auth_provider.logout()
    return {"status": "logged_out"}


@router.get("/status/{broker}")
async def status(auth_provider: AuthProvider = Depends(get_auth_provider)):
    """Check whether a valid access token is stored for this broker."""
    return {"authenticated": auth_provider.authenticated}
