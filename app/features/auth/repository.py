from __future__ import annotations

from datetime import datetime
from typing import NotRequired, TypedDict, Unpack

from tortoise.expressions import Q

from .models import AccessSession, ApiKey, RefreshToken

# ── Session ───────────────────────────────────────────────────────────────────


class SessionCreateData(TypedDict):
    user_id: str
    jti: str
    expires_at: datetime
    ip_address: NotRequired[str | None]
    user_agent: NotRequired[str | None]
    is_active: NotRequired[bool]


async def create_session(**data: Unpack[SessionCreateData]) -> AccessSession:
    return await AccessSession.create(**data)


async def revoke_session_by_jti(jti: str) -> bool:
    updated = await AccessSession.filter(jti=jti, is_active=True).update(is_active=False)
    return updated > 0


async def list_active_sessions(user_id: str, limit: int = 50) -> list[AccessSession]:
    print(f"auth/repository, user_id: {user_id}, limit: {limit}")
    rows = (
        await AccessSession.filter(user_id=user_id, is_active=True)
        .order_by("-created_at")
        .limit(limit)
    )
    print(f"auth/repository end , user_id: {user_id}, limit: {limit}")
    return list(rows)


# ── Refresh Tokens ────────────────────────────────────────────────────────────


class RefreshCreateData(TypedDict):
    user_id: str
    family_id: str
    jti: str
    token_hash: str
    expires_at: datetime
    ip_address: NotRequired[str | None]
    user_agent: NotRequired[str | None]
    is_active: NotRequired[bool]


async def create_refresh_token(**data: Unpack[RefreshCreateData]) -> RefreshToken:
    return await RefreshToken.create(**data)


async def get_active_refresh_by_hash(token_hash: str) -> RefreshToken | None:
    now = datetime.utcnow()
    return await RefreshToken.get_or_none(
        token_hash=token_hash,
        is_active=True,
        expires_at__gt=now,
    )


async def mark_refresh_used(token_id: str) -> None:
    await RefreshToken.filter(id=token_id).update(last_used_at=datetime.utcnow())


async def revoke_refresh(token_id: str) -> bool:
    updated = await RefreshToken.filter(id=token_id, is_active=True).update(
        is_active=False, revoked_at=datetime.utcnow()
    )
    return updated > 0


async def revoke_refresh_family(family_id: str) -> int:
    updated = await RefreshToken.filter(family_id=family_id, is_active=True).update(
        is_active=False, revoked_at=datetime.utcnow()
    )
    return updated


# ── API Keys ──────────────────────────────────────────────────────────────────


class ApiKeyCreateData(TypedDict):
    user_id: str
    key_hash: str
    scopes: list[str]
    expires_at: NotRequired[datetime | None]
    is_revoked: NotRequired[bool]


async def create_api_key(**data: Unpack[ApiKeyCreateData]) -> ApiKey:
    return await ApiKey.create(**data)


async def get_valid_api_key_by_hash(key_hash: str) -> ApiKey | None:
    now = datetime.utcnow()
    return await (
        ApiKey.filter(key_hash=key_hash, is_revoked=False)
        .filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
        .first()
    )


async def record_api_key_usage(api_key_id: str) -> None:
    await ApiKey.filter(id=api_key_id).update(last_used_at=datetime.utcnow())


async def revoke_api_key(api_key_id: str) -> bool:
    updated = await ApiKey.filter(id=api_key_id, is_revoked=False).update(is_revoked=True)
    return updated > 0


async def list_api_keys(user_id: str, limit: int = 200) -> list[ApiKey]:
    rows = await ApiKey.filter(user_id=user_id).order_by("-created_at").limit(limit)
    return list(rows)


async def get_session_by_jti(jti: str) -> AccessSession | None:
    """
    jti(Access 토큰의 JTI)로 세션 한 건 조회.
    - 존재하지 않으면 None
    - is_active 여부는 호출부에서 판단(get_current_user 등)
    """
    return await AccessSession.get_or_none(jti=jti)


async def touch_api_key_last_used_by_hash(key_hash: str, when: datetime) -> None:
    await ApiKey.filter(key_hash=key_hash).update(last_used_at=when)
