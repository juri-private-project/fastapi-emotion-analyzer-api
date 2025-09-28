# app/features/auth/service.py
from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import os
import secrets
import uuid

from fastapi import Header, HTTPException, status

from app.features.users.models import User as UserModel
from app.features.users.repository import get_user_by_id
from app.features.users.service import authenticate

from . import repository as repo

# ─────────────────────────────────────────────────────────────
# 설정
# ─────────────────────────────────────────────────────────────
ACCESS_TTL_MIN = int(os.getenv("ACCESS_TTL_MIN", "30"))
REFRESH_TTL_DAYS = int(os.getenv("REFRESH_TTL_DAYS", "30"))
REFRESH_HASH_PEPPER = os.getenv("JWT_REFRESH_HASH_PEPPER", "pepper-dev")


# ─────────────────────────────────────────────────────────────
# 요청 컨텍스트 의존성 (현재 사용자 / API Key 스코프)
# ─────────────────────────────────────────────────────────────
async def get_current_user(
    x_user_id: str | None = Header(default=None, alias="X-User-Id"),
) -> UserModel:
    """
    헤더 X-User-Id 기준으로 현재 사용자 로드.
    (실운영에선 JWT 검증으로 대체 가능)
    """
    if not x_user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing_user_id")
    user = await get_user_by_id(x_user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid_user")
    return user


async def get_current_apikey_scopes(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> list[str]:
    """
    Authorization: ApiKey <raw> → 해시 조회 → 유효하면 scopes 반환, 아니면 [].
    """
    if not authorization or not authorization.startswith("ApiKey "):
        return []
    raw = authorization.split(" ", 1)[1].strip()
    if not raw:
        return []
    key_hash = hash_api_key(raw)
    rec = await repo.get_valid_api_key_by_hash(key_hash)
    if not rec:
        return []
    return list(rec.scopes or [])


# ─────────────────────────────────────────────────────────────
# 내부 헬퍼
# ─────────────────────────────────────────────────────────────
def _now() -> datetime:
    # DB는 naive UTC로 저장 중이므로 utcnow() 유지
    return datetime.utcnow()


def _hash_refresh(raw: str) -> str:
    h = hashlib.sha256()
    h.update(REFRESH_HASH_PEPPER.encode("utf-8"))
    h.update(raw.encode("utf-8"))
    return h.hexdigest()


def _new_access() -> tuple[str, datetime]:
    jti = str(uuid.uuid4())
    exp = _now() + timedelta(minutes=ACCESS_TTL_MIN)
    return jti, exp


def new_refresh_components(family_id: str | None = None) -> tuple[str, str, datetime, str]:
    """
    반환: (raw, token_hash, expires_at, family_id)
    """
    raw = secrets.token_urlsafe(48)
    token_hash = _hash_refresh(raw)
    exp = _now() + timedelta(days=REFRESH_TTL_DAYS)
    fam = family_id or str(uuid.uuid4())
    return raw, token_hash, exp, fam


def new_api_key_raw() -> str:
    return secrets.token_urlsafe(40)


def hash_api_key(raw: str) -> str:
    h = hashlib.sha256()
    h.update(raw.encode("utf-8"))
    return h.hexdigest()


# ─────────────────────────────────────────────────────────────
# 인증 플로우
# ─────────────────────────────────────────────────────────────
async def login(
    identifier: str,
    password: str,
    *,
    ip: str | None,
    ua: str | None,
    user_id_hint: str | None = None,  # 사용하지 않아도 시그니처 유지
) -> dict:
    user = await authenticate(identifier, password)
    if not user:
        # ruff B904 대응은 라우터에서 from e 체인 처리
        raise ValueError("invalid_credentials")

    # 액세스
    access_jti, access_exp = _new_access()
    await repo.create_session(
        user_id=str(user.id),
        jti=access_jti,
        expires_at=access_exp,
        ip_address=ip,
        user_agent=ua,
    )

    # 리프레시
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
        "refresh_token": raw,  # 원문 1회만 반환
        "refresh_expires_at": refresh_exp,
    }


async def refresh(refresh_raw: str, *, ip: str | None, ua: str | None) -> dict:
    token_hash = _hash_refresh(refresh_raw)
    rec = await repo.get_active_refresh_by_hash(token_hash)
    if not rec:
        raise ValueError("invalid_refresh")

    # 사용 흔적
    await repo.mark_refresh_used(str(rec.id))

    # 로테이션: 기존 revoke + 새 발급(같은 family)
    await repo.revoke_refresh(str(rec.id))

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

    # 새 액세스 세션
    access_jti, access_exp = _new_access()
    await repo.create_session(
        user_id=rec.user_id,
        jti=access_jti,
        expires_at=access_exp,
        ip_address=ip,
        user_agent=ua,
    )

    return {
        "access_jti": access_jti,
        "access_expires_at": access_exp,
        "refresh_token": raw,
        "refresh_expires_at": new_exp,
    }


async def logout(access_jti: str) -> bool:
    return await repo.revoke_session_by_jti(access_jti)


# ─────────────────────────────────────────────────────────────
# API Key 발급/관리
# ─────────────────────────────────────────────────────────────
async def issue_api_key(
    *, user_id: str, scopes: list[str], expires_at: datetime | None
) -> tuple[str, str]:
    raw = new_api_key_raw()
    key_hash = hash_api_key(raw)
    rec = await repo.create_api_key(
        user_id=user_id,
        key_hash=key_hash,
        scopes=scopes,
        expires_at=expires_at,
    )
    return str(rec.id), raw


async def revoke_api_key(api_key_id: str) -> bool:
    return await repo.revoke_api_key(api_key_id)


async def list_sessions(user_id: str, limit: int = 50):
    return await repo.list_active_sessions(user_id, limit)


async def list_api_keys(user_id: str, limit: int = 200):
    return await repo.list_api_keys(user_id, limit)
