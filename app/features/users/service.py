from __future__ import annotations

import base64
import hashlib
import secrets
from typing import Final
import uuid

from app.features.users.schemas import UserCreateData, UserUpdateData

from . import repository as repo
from .models import User, UserRole

# ── 파라미터 정책(환경/보안요구에 맞춰 조정) ─────────────────────────────
PBKDF_ITER: Final[int] = 240_000  # 반복 횟수(연산비용↑)
PBKDF_ALGO: Final[str] = "sha256"  # HMAC 기반 PRF
SALT_LEN: Final[int] = 16  # 솔트 길이(바이트)


def _pbkdf2_hash(password: str, *, salt: bytes, iterations: int = PBKDF_ITER) -> str:
    """
    내부용: raw password + salt + iterations → 파생키(dk) 생성 후 base64 인코딩 문자열 반환.
    - password: 사용자 평문 패스워드
    - salt: `secrets.token_bytes()` 등으로 생성한 랜덤 바이트
    - iterations: 반복 횟수(높을수록 느려짐 = 공격 비용↑)
    """
    dk = hashlib.pbkdf2_hmac(PBKDF_ALGO, password.encode("utf-8"), salt, iterations)
    # DB에는 이진 대신 문자열 저장을 위해 base64로 인코딩
    return base64.b64encode(dk).decode("ascii")


def hash_password(raw: str) -> str:
    """
    새로운 패스워드를 해싱해 DB에 저장할 **최종 문자열**을 만든다.
    반환 포맷: "pbkdf2$<iterations>$<salt_b64>$<hash_b64>"
    - 솔트는 매번 새로 생성(동일 비번이라도 결과 달라짐)
    - iterations는 포맷에 포함되어 추후 정책 변경/검증에 사용 가능
    """
    salt = secrets.token_bytes(SALT_LEN)  # 예측 불가능한 랜덤 솔트
    hash_b64 = _pbkdf2_hash(raw, salt=salt, iterations=PBKDF_ITER)
    salt_b64 = base64.b64encode(salt).decode("ascii")
    return f"pbkdf2${PBKDF_ITER}${salt_b64}${hash_b64}"


def verify_password(raw: str, stored: str) -> bool:
    """
    사용자가 제출한 평문(raw)과 DB의 저장값(stored)을 검증한다.
    - 저장 포맷을 파싱해 동일 파라미터로 재계산
    - 결과 비교는 `secrets.compare_digest`로 시간차 공격 방지
    - 포맷이 다르거나 파싱 실패 시 False
    """
    try:
        scheme, iter_s, salt_b64, hash_b64 = stored.split("$", 3)
        if scheme != "pbkdf2":
            return False
        iterations = int(iter_s)
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = _pbkdf2_hash(raw, salt=salt, iterations=iterations)
        return secrets.compare_digest(expected, hash_b64)
    except Exception:
        # 포맷 오류, base64 디코딩 실패 등은 곧 인증 실패
        return False


# ── User use-cases ────────────────────────────────────────────────────────────


async def get_user_by_identifier(identifier: str) -> User | None:
    """
    identifier가 이메일이면 이메일로, 아니면 username으로 조회.
    """
    if "@" in identifier:
        return await repo.get_user_by_email(identifier)
    return await repo.get_user_by_username(identifier)


async def register_user(
    *,
    username: str,
    email: str,
    phone_number: str,
    password: str,
    role: str = "user",
    is_active: bool = True,
) -> User:
    if await repo.get_user_by_username(username):
        raise ValueError("이미 존재하는 username입니다.")
    if await repo.get_user_by_email(email):
        raise ValueError("이미 존재하는 email입니다.")

    role_enum: UserRole = UserRole(role)
    u = uuid.uuid4()

    payload: UserCreateData = {
        "id": str(u),
        "id_bin_hex": u.hex,  # 하이픈 없는 32자
        "username": username,
        "email": email,
        "phone_number": phone_number,
        "password_hash": hash_password(password),
        "role": role_enum,
        "is_active": is_active,
    }
    user = await repo.create_user(**payload)
    return user


async def authenticate(identifier: str, password: str) -> User | None:
    user = await get_user_by_identifier(identifier)
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


async def update_profile(
    *,
    user_id: str,
    email: str | None = None,
    phone_number: str | None = None,
    password: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
) -> User | None:
    payload: UserUpdateData = {}  # ✅ total=False TypedDict
    if email is not None:
        payload["email"] = email
    if phone_number is not None:
        payload["phone_number"] = phone_number
    if password is not None:
        payload["password_hash"] = hash_password(password)
    if role is not None:
        payload["role"] = UserRole(role)  # Enum 변환
    if is_active is not None:
        payload["is_active"] = is_active

    updated = await repo.update_user(user_id, **payload)
    return updated
