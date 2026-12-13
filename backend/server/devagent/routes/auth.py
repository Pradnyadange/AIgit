"""Supabase PKCE GitHub OAuth routes for DevAgent."""
from __future__ import annotations

import base64
import hashlib
import secrets
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from ..config import get_settings

router = APIRouter(prefix="/auth", tags=["auth"])


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


@router.get("/github")
async def github_oauth_start(request: Request) -> RedirectResponse:
    """Redirect user to Supabase GitHub OAuth (PKCE)."""
    settings = get_settings()
    if not settings.SUPABASE_URL:
        raise HTTPException(status_code=503, detail="Supabase OAuth is not configured")

    verifier, challenge = _pkce_pair()
    request.session["pkce_verifier"] = verifier

    callback_url = str(request.url_for("github_oauth_callback"))
    params = urlencode(
        {
            "provider": "github",
            "redirect_to": callback_url,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "scopes": "read:user repo:status",
        }
    )
    return RedirectResponse(
        url=f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/authorize?{params}",
        status_code=302,
    )


@router.get("/callback")
async def github_oauth_callback(
    request: Request, code: str | None = None, error: str | None = None
) -> RedirectResponse:
    """Exchange PKCE code for Supabase session and store token in httpOnly cookie."""
    if error or not code:
        return RedirectResponse(url="/?error=OAuth+login+failed", status_code=303)

    settings = get_settings()
    verifier = request.session.pop("pkce_verifier", None)
    if not verifier:
        raise HTTPException(status_code=400, detail="Missing PKCE verifier")

    async with httpx.AsyncClient() as client:
        res = await client.post(
            f"{settings.SUPABASE_URL.rstrip('/')}/auth/v1/token?grant_type=pkce",
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Content-Type": "application/json",
            },
            json={"auth_code": code, "code_verifier": verifier},
        )
    if res.status_code != 200:
        return RedirectResponse(url="/?error=OAuth+exchange+failed", status_code=303)

    data = res.json()
    access_token = data.get("access_token", "")
    provider_token = data.get("provider_token", "")

    resp = RedirectResponse(url="/dashboard", status_code=303)
    resp.set_cookie(
        key="devagent_jwt",
        value=access_token,
        httponly=True,
        samesite="lax",
        max_age=86400,
    )
    if provider_token:
        request.session["oauth_provider_token"] = provider_token
    return resp


@router.post("/logout")
@router.get("/logout")
async def oauth_logout(request: Request) -> RedirectResponse:
    """Clear session and httpOnly JWT cookie."""
    request.session.clear()
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie("devagent_jwt")
    return resp


@router.post("/disconnect-github")
async def disconnect_github(request: Request) -> dict[str, str]:
    """Revoke/clear stored GitHub provider token and log out."""
    request.session.pop("oauth_provider_token", None)
    request.session.clear()
    return {"status": "disconnected"}
