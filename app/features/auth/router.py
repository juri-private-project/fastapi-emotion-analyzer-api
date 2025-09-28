# app/features/auth/router.py
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, Response, status
import jwt

from app.core.auth import CurrentUser
from app.core.config import settings

from .schemas import ApiKeyCreateIn, ApiKeyOut, LoginIn, RefreshIn, SessionOut, TokenOut
from .service import (
    ACCESS_COOKIE,  # 액세스 JWT를 쿠키로 운용할 때 사용할 쿠키 키(정책에 따라 미사용 가능)
    REFRESH_COOKIE_NAME,  # __Host- 접두 리프레시 쿠키 이름(보안 규칙상 path 고정)
    issue_api_key,
    login,
    refresh,
)
from .service import list_api_keys as svc_list_keys
from .service import list_sessions as svc_list_sessions
from .service import logout as svc_logout

router = APIRouter(prefix="/auth", tags=["auth"])


# ─────────────────────────────────────────────────────────────
# POST /auth/login
# - 자격 증명(identifier/password)로 로그인
# - 성공 시: 서버 세션 생성 + Access JWT(응답) + Refresh 원문(응답 & 쿠키 저장)
#   · Refresh는 1회성/로테이션 전제로 JSON에도 담기지만, 기본 사용은 쿠키로 유도
#   · x-forwarded-for / user-agent는 감사로그/세션 정보에 남김
# ─────────────────────────────────────────────────────────────
@router.post("/login", response_model=TokenOut)
async def login_route(body: LoginIn, request: Request, response: Response):
    xff = request.headers.get("x-forwarded-for")
    ua = request.headers.get("user-agent")

    try:
        out = await login(body.identifier, body.password, ip=xff, ua=ua)

        # 리프레시 토큰은 HttpOnly 쿠키에 저장(경로 제한으로 CSRF 표면 축소)
        response.set_cookie(
            key=REFRESH_COOKIE_NAME,
            value=out["refresh_token"],
            httponly=True,
            secure=True,  # ✅ 배포 환경 필수
            samesite="lax",  # 크로스 도메인 필요 시 "none"+secure
            path="/auth/refresh",  # 이 경로로만 자동 전송되어 오남용 방지
            max_age=60 * 60 * 24 * 30,  # 30일
        )
        return TokenOut(**out)
    except ValueError as e:
        # 인증 실패(아이디/비번 틀림 등)
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "아이디 또는 비밀번호가 올바르지 않습니다."
        ) from e


# ─────────────────────────────────────────────────────────────
# POST /auth/refresh
# - 리프레시 원문으로 새로운 Access JWT/세션을 발급
# - 기본은 __Host-refresh 쿠키를 사용하고, body.refresh_token이 있으면 우선 사용
# - 성공 시 서버 측 refresh 로테이션(이전 리프레시 revoke, 새 리프레시 발급)
# ─────────────────────────────────────────────────────────────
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


# ─────────────────────────────────────────────────────────────
# POST /auth/logout
# - 현재 액세스 세션(JTI)을 철회(블랙리스트). Bearer 또는 쿠키에서 JTI 추출.
# - __Host-refresh 쿠키는 클라이언트에서 삭제(서버 측 전량 revoke 플로우는 별도 권장)
# - 액세스 쿠키를 쓰는 정책이라면 함께 삭제해 클라이언트 상태 정리
# ─────────────────────────────────────────────────────────────
@router.post("/logout")
async def logout_route(request: Request, response: Response, _user: CurrentUser):
    jti: str | None = None

    # 1) 우선 Authorization: Bearer <JWT> 확인
    auth = request.headers.get("authorization")
    if auth and auth.startswith("Bearer "):
        token = auth.split(" ", 1)[1].strip()
        try:
            claims = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
            jti = claims.get("jti")
        except Exception:
            jti = None

    # 2) 보조: 액세스 쿠키가 있다면 여기서도 jti 추출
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

    # 3) 서버 세션 철회(베스트에포트)
    if jti:
        try:
            await svc_logout(jti)
        except Exception:
            # 로깅만 하고 진행
            pass

    # 4) 리프레시 쿠키 제거(서버에서 해시 revoke까지 할 거면 별도 엔드포인트/서비스 분리 권장)
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/auth/refresh",
        secure=True,
        httponly=True,
        samesite="lax",
    )

    # 5) (정책) 액세스 쿠키를 병행 운용 중이라면 함께 삭제
    response.delete_cookie(
        key=ACCESS_COOKIE,
        path="/",
        secure=True,
        httponly=True,
        samesite="lax",
    )

    return {"ok": True}


# ─────────────────────────────────────────────────────────────
# GET /auth/sessions
# - 현재 로그인한 사용자 소유의 활성(또는 최근) 세션 목록 조회
# - 디바이스별 로그인 관리(내 기기 목록) 화면에서 활용
# ─────────────────────────────────────────────────────────────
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


# ─────────────────────────────────────────────────────────────
# POST /auth/apikeys
# - 서버-투-서버/백오피스 등 자동화 호출용 API 키 발급
# - 응답에 원문 key_raw가 포함되며, 이후 다시 조회할 수 없으니 클라이언트가 보관 필요
# - DB에는 key_hash(해시)만 저장됨
# ─────────────────────────────────────────────────────────────
@router.post("/apikeys", response_model=ApiKeyOut)
async def create_apikey_route(user: CurrentUser, body: ApiKeyCreateIn):
    key_id, raw = await issue_api_key(
        user_id=str(user.id), scopes=body.scopes, expires_at=body.expires_at
    )
    return ApiKeyOut(id=key_id, key_raw=raw, scopes=body.scopes, expires_at=body.expires_at)


# ─────────────────────────────────────────────────────────────
# GET /auth/apikeys
# - 내가 가진 API 키 목록(해시/만료/철회/마지막 사용 시각 등 메타) 조회
# - 원문은 절대 반환하지 않음(발급 시 1회만 노출)
# ─────────────────────────────────────────────────────────────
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
