# app/features/auth/router.py
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status
import jwt

from app.core.auth import CurrentUser
from app.core.config import settings

from .schemas import ApiKeyCreateIn, ApiKeyOut, LoginIn, RefreshIn, SessionOut, TokenOut
from .service import (
    ACCESS_COOKIE,
    REFRESH_COOKIE_NAME,
    issue_api_key,
    login,
    refresh,
)
from .service import (
    list_api_keys as svc_list_keys,
)
from .service import (
    list_sessions as svc_list_sessions,
)
from .service import (
    logout as svc_logout,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenOut)
async def login_route(body: LoginIn, request: Request, response: Response):
    xff = request.headers.get("x-forwarded-for")
    ua = request.headers.get("user-agent")

    try:
        out = await login(body.identifier, body.password, ip=xff, ua=ua)

        # 리프레시 토큰은 쿠키에만 저장(원문은 응답 JSON에도 포함되지만, 1회성으로 취급)
        response.set_cookie(
            key=REFRESH_COOKIE_NAME,
            value=out["refresh_token"],
            httponly=True,
            secure=True,  # 배포 환경 필수
            samesite="lax",  # 크로스 도메인 필요하면 "none"+secure
            path="/auth/refresh",  # 이 경로로만 전송
            max_age=60 * 60 * 24 * 30,  # 30일
        )

        return TokenOut(**out)
    except ValueError as e:
        # 인증 실패
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "아이디 또는 비밀번호가 올바르지 않습니다."
        ) from e


@router.post("/refresh", response_model=TokenOut)
async def refresh_route(body: RefreshIn, request: Request):
    raw = body.refresh_token or request.cookies.get(REFRESH_COOKIE_NAME, "")
    if not raw:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "리프레시 토큰이 없습니다.")

    xff = request.headers.get("x-forwarded-for")
    ua = request.headers.get("user-agent")

    try:
        out = await refresh(raw, ip=xff, ua=ua)
    except ValueError as e:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "리프레시 토큰이 유효하지 않습니다."
        ) from e

    return TokenOut(**out)


@router.post("/logout")
async def logout_route(request: Request, response: Response, _user: CurrentUser):
    """
    - Authorization: Bearer <JWT> 또는 access_token 쿠키에서 jti 추출 → 해당 세션 철회
    - __Host-refresh 쿠키는 클라이언트에서 삭제(서버 철회는 별도 플로우로 권장)
    - 쿠키 삭제로 클라이언트 측 상태 정리
    """
    # 1) 액세스 세션 철회(JTI 추출)
    jti: str | None = None

    # 1-1) Bearer 우선
    auth = request.headers.get("authorization")
    if auth and auth.startswith("Bearer "):
        token = auth.split(" ", 1)[1].strip()
        try:
            claims = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            jti = claims.get("jti")
        except Exception:
            jti = None

    # 1-2) 액세스 쿠키 보조
    if not jti:
        access_cookie = request.cookies.get(ACCESS_COOKIE)
        if access_cookie:
            try:
                claims = jwt.decode(
                    access_cookie, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
                )
                jti = claims.get("jti")
            except Exception:
                jti = None

    if jti:
        try:
            await svc_logout(jti)  # 서버 세션 철회(블랙리스트)
        except Exception:
            # 로깅만 하고 진행
            pass

    # 2) 리프레시 쿠키 삭제(서버 측 revoke는 별도 엔드포인트/서비스로 관리 권장)
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/auth/refresh",
        secure=True,
        httponly=True,
        samesite="lax",
    )

    # 3) (선택) 액세스 쿠키 정책일 때만 삭제
    response.delete_cookie(
        key=ACCESS_COOKIE,
        path="/",
        secure=True,
        httponly=True,
        samesite="lax",
    )

    return {"ok": True}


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
