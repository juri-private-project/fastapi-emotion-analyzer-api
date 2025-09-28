from __future__ import annotations

from fastapi import APIRouter, Header, HTTPException

from app.core.auth import CurrentUser

from .schemas import ApiKeyCreateIn, ApiKeyOut, LoginIn, LogoutIn, RefreshIn, SessionOut, TokenOut
from .service import (
    issue_api_key,
    login,
    logout,
    refresh,
)
from .service import (
    list_api_keys as svc_list_keys,
)
from .service import (
    list_sessions as svc_list_sessions,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
async def login_route(
    body: LoginIn,
    x_forwarded_for: str | None = Header(None),
    user_agent: str | None = Header(None),
):
    try:
        out = await login(body.identifier, body.password, ip=x_forwarded_for, ua=user_agent)
        return TokenOut(**out)
    except ValueError as e:
        raise HTTPException(401, "invalid_credentials") from e


@router.post("/refresh", response_model=TokenOut)
async def refresh_route(
    body: RefreshIn,
    x_forwarded_for: str | None = Header(None),
    user_agent: str | None = Header(None),
):
    try:
        out = await refresh(body.refresh_token, ip=x_forwarded_for, ua=user_agent)
        return TokenOut(**out)
    except ValueError as e:
        raise HTTPException(401, "invalid_refresh") from e


@router.post("/logout")
async def logout_route(body: LogoutIn, _user: CurrentUser):
    ok = await logout(body.access_jti)  # ✅ 본인 세션 전제로
    return {"ok": ok}


@router.get("/sessions", response_model=list[SessionOut])
async def list_sessions_route(user: CurrentUser):
    rows = await svc_list_sessions(str(user.id), limit=50)
    return [
        SessionOut(
            jti=r.jti,
            ip_address=r.ip_address,
            user_agent=r.user_agent,
            expires_at=r.expires_at,
            is_active=r.is_active,
            created_at=r.created_at,
        )
        for r in rows
    ]


@router.post("/apikeys", response_model=ApiKeyOut)
async def create_apikey_route(user: CurrentUser, body: ApiKeyCreateIn):
    key_id, raw = await issue_api_key(
        user_id=str(user.id), scopes=body.scopes, expires_at=body.expires_at
    )
    return ApiKeyOut(id=key_id, key_raw=raw, scopes=body.scopes, expires_at=body.expires_at)


@router.get("/apikeys")
async def list_apikeys_route(user: CurrentUser):
    rows = await svc_list_keys(str(user.id), 200)
    return [
        {
            "id": str(r.id),
            "scopes": r.scopes,
            "expires_at": r.expires_at,
            "is_revoked": r.is_revoked,
            "last_used_at": r.last_used_at,
            "created_at": r.created_at,
        }
        for r in rows
    ]
