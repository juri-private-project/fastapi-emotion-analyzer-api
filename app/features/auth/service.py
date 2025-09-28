# app/features/auth/service.py
from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import secrets
from typing import Final
import uuid

from fastapi import Header, HTTPException, Request, status
import jwt

from app.core.config import settings
from app.features.users.models import User as UserModel
from app.features.users.repository import get_user_by_id
from app.features.users.service import authenticate

from . import repository as repo

# ─────────────────────────────────────────────────────────────
# 상수/설정
# ─────────────────────────────────────────────────────────────
REFRESH_COOKIE_NAME: Final[str] = "__Host-refresh"
ACCESS_COOKIE: Final[str] = "access_token"
CSRF_HEADER: Final[str] = "X-CSRF-Token"  # 이중제출 토큰 헤더
REQUIRE_CSRF_FOR_COOKIES: Final[bool] = False  # 쿠키 인증 시 CSRF 강제 여부


# ─────────────────────────────────────────────────────────────
# 공통 유틸
# ─────────────────────────────────────────────────────────────
def _now() -> datetime:
    """UTC naive(datetime.utcnow) – DB가 naive UTC로 저장 중인 전제."""
    return datetime.utcnow()


def _hash_refresh(raw: str) -> str:
    """리프레시 원문 → 고정 PEPPER로 SHA-256 해시(원문은 DB에 저장하지 않음)."""
    h = hashlib.sha256()
    h.update(settings.JWT_REFRESH_HASH_PEPPER.encode("utf-8"))
    h.update(raw.encode("utf-8"))
    return h.hexdigest()


def _new_access() -> tuple[str, datetime]:
    """새 세션 JTI와 만료시각(서버 세션용)을 생성."""
    jti = str(uuid.uuid4())
    exp = _now() + timedelta(minutes=settings.JWT_ACCESS_EXPIRES_MIN)
    return jti, exp


def new_refresh_components(family_id: str | None = None) -> tuple[str, str, datetime, str]:
    """
    리프레시 토큰 원문/해시/만료/family_id 생성.
    반환: (raw, token_hash, expires_at, family_id)
    """
    raw = secrets.token_urlsafe(48)
    token_hash = _hash_refresh(raw)
    exp = _now() + timedelta(days=settings.JWT_REFRESH_EXPIRES_DAYS)
    fam = family_id or str(uuid.uuid4())
    return raw, token_hash, exp, fam


def new_api_key_raw() -> str:
    return secrets.token_urlsafe(40)


def hash_api_key(raw: str) -> str:
    h = hashlib.sha256()
    h.update(raw.encode("utf-8"))
    return h.hexdigest()


# ─────────────────────────────────────────────────────────────
# 현재 사용자 의존성(Swagger 파라미터 숨김: Request에서 직접 읽기)
# ─────────────────────────────────────────────────────────────
def _extract_jwt_from_request(request: Request) -> str:
    """쿠키→CSRF→Bearer 우선순위로 JWT를 추출."""
    # 1) 쿠키 우선
    token = request.cookies.get(ACCESS_COOKIE)
    if token:
        if REQUIRE_CSRF_FOR_COOKIES and not request.headers.get(CSRF_HEADER):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF 토큰이 필요합니다.",
            )
        return token
    # 2) Authorization: Bearer
    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        return auth.split(" ", 1)[1].strip()
    # 3) 없음
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="인증 토큰이 없습니다.")


async def _validate_and_load_user(jwt_token: str) -> UserModel:
    """JWT 검증→클레임 확인→세션 유효성→사용자 로드."""
    try:
        payload = jwt.decode(jwt_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="유효하지 않은 토큰입니다.",
        ) from None

    user_id = payload.get("sub")
    jti = payload.get("jti")
    exp = payload.get("exp")
    if not user_id or not jti:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰 클레임이 유효하지 않습니다.",
        )
    if isinstance(exp, (int | float)) and datetime.utcfromtimestamp(exp) < _now():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="토큰이 만료되었습니다.",
        )

    sess = await repo.get_session_by_jti(jti)
    if not sess or not sess.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="세션이 만료되었거나 철회되었습니다.",
        )

    user = await get_user_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="유효하지 않은 사용자입니다.",
        )
    return user


# ─────────────────────────────────────────────────────────────
# 현재 사용자 의존성
# ─────────────────────────────────────────────────────────────
async def get_current_user(request: Request) -> UserModel:
    jwt_token = _extract_jwt_from_request(request)
    return await _validate_and_load_user(jwt_token)


# ─────────────────────────────────────────────────────────────
# JWT 발급
# ─────────────────────────────────────────────────────────────
def mint_access_jwt(
    user_id: str, *, jti: str | None = None, ttl_min: int = settings.JWT_ACCESS_EXPIRES_MIN
) -> tuple[str, datetime]:
    """
    세션 JTI를 포함한 Access JWT 발급.
    반환: (jwt_token, expires_at_utc)
    """
    iat_dt = _now()
    exp_dt = iat_dt + timedelta(minutes=ttl_min)
    claims = {
        "sub": user_id,
        "jti": jti or str(uuid.uuid4()),
        "iat": int(iat_dt.timestamp()),
        "exp": int(exp_dt.timestamp()),
    }
    token = jwt.encode(claims, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return token, exp_dt


# ─────────────────────────────────────────────────────────────
# 인증 플로우
# ─────────────────────────────────────────────────────────────
async def login(
    identifier: str,
    password: str,
    *,
    ip: str | None,
    ua: str | None,
    user_id_hint: str | None = None,  # 시그니처 유지용(미사용)
) -> dict:
    """
    1) 사용자 인증 → 2) 서버 세션 생성(jti/만료) → 3) Access JWT 발급
    4) Refresh 발급(원문 1회 반환) + DB에는 해시 저장
    """
    user = await authenticate(identifier, password)
    if not user:
        raise ValueError("아이디 또는 비밀번호가 올바르지 않습니다.")

    # 서버 세션
    access_jti, access_exp = _new_access()
    await repo.create_session(
        user_id=str(user.id),
        jti=access_jti,
        expires_at=access_exp,
        ip_address=ip,
        user_agent=ua,
    )

    # Access JWT (클라이언트 보관)
    access_token, _ = mint_access_jwt(
        user_id=str(user.id), jti=access_jti, ttl_min=settings.JWT_ACCESS_EXPIRES_MIN
    )

    # Refresh 로테이션 가족 생성
    raw, token_hash, refresh_exp, family_id = new_refresh_components()
    await repo.create_refresh_token(
        user_id=str(user.id),
        family_id=family_id,
        jti=str(uuid.uuid4()),
        token_hash=token_hash,
        expires_at=refresh_exp,
        ip_address=ip,
        user_agent=ua,
    )

    return {
        "user_id": str(user.id),
        "access_jti": access_jti,
        "access_expires_at": access_exp,
        "access_token": access_token,
        "refresh_token": raw,
        "refresh_expires_at": refresh_exp,
    }


async def refresh(refresh_raw: str, *, ip: str | None, ua: str | None) -> dict:
    """
    유효한 refresh_raw(원문) → 해시 조회 → 사용 흔적 기록 → 기존 revoke
    → 새 refresh 발급(같은 family) → 새 access 세션+JWT 발급
    """
    token_hash = _hash_refresh(refresh_raw)
    rec = await repo.get_active_refresh_by_hash(token_hash)
    if not rec:
        raise ValueError("리프레시 토큰이 유효하지 않습니다.")

    await repo.mark_refresh_used(str(rec.id))  # 최종 사용 시각 등
    await repo.revoke_refresh(str(rec.id))  # 재사용 방지를 위해 기존 즉시 폐기

    # 새 refresh
    raw, new_hash, new_exp, fam = new_refresh_components(family_id=rec.family_id)
    await repo.create_refresh_token(
        user_id=rec.user_id,
        family_id=fam,
        jti=str(uuid.uuid4()),
        token_hash=new_hash,
        expires_at=new_exp,
        ip_address=ip,
        user_agent=ua,
    )

    # 새 access 세션+JWT
    access_jti, access_exp = _new_access()
    await repo.create_session(
        user_id=rec.user_id,
        jti=access_jti,
        expires_at=access_exp,
        ip_address=ip,
        user_agent=ua,
    )
    access_token, _ = mint_access_jwt(
        user_id=rec.user_id, jti=access_jti, ttl_min=settings.JWT_ACCESS_EXPIRES_MIN
    )

    return {
        "user_id": rec.user_id,
        "access_jti": access_jti,
        "access_expires_at": access_exp,
        "access_token": access_token,
        "refresh_token": raw,  # 새 원문(1회 반환)
        "refresh_expires_at": new_exp,
    }


async def logout(access_jti: str) -> bool:
    """현재 액세스 세션을 서버에서 철회(블랙리스트화)."""
    return await repo.revoke_session_by_jti(access_jti)


# ─────────────────────────────────────────────────────────────
# API Key
# ─────────────────────────────────────────────────────────────
async def issue_api_key(
    *, user_id: str, scopes: list[str], expires_at: datetime | None
) -> tuple[str, str]:
    raw = new_api_key_raw()
    key_hash = hash_api_key(raw)
    await repo.create_api_key(
        user_id=user_id,
        key_hash=key_hash,
        scopes=scopes,
        expires_at=expires_at,
    )
    return key_hash, raw  # (DB 식별자 대신 해시/원문을 반환하고 싶다면 이 형태로 통일)


async def revoke_api_key(api_key_id: str) -> bool:
    return await repo.revoke_api_key(api_key_id)


async def list_sessions(user_id: str, limit: int = 50):
    return await repo.list_active_sessions(user_id, limit)


async def list_api_keys(user_id: str, limit: int = 200):
    return await repo.list_api_keys(user_id, limit)


# ─────────────────────────────────────────────────────────────
# API Key 스코프 의존성
# ─────────────────────────────────────────────────────────────
async def get_current_apikey_scopes(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> list[str]:
    """
    Authorization: ApiKey <raw> → SHA-256 해시 조회 → 유효(비철회/비만료)면 scopes 반환.
    실패/없음이면 빈 리스트 반환.
    """
    if not authorization or not authorization.startswith("ApiKey "):
        return []

    raw = authorization.split(" ", 1)[1].strip()
    if not raw:
        return []

    key_hash = hash_api_key(raw)

    rec = await repo.get_valid_api_key_by_hash(key_hash)
    if rec is None:
        return []

    # 만료/철회 확인
    now = _now()
    if rec.is_revoked:
        return []
    if rec.expires_at is not None and rec.expires_at <= now:
        return []

    # 마지막 사용 시각 갱신(베스트에포트)
    try:
        await repo.touch_api_key_last_used_by_hash(str(rec.id), now)
    except Exception:
        # 로깅만 하고 계속 진행
        pass

    return list(rec.scopes or [])
