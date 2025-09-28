from __future__ import annotations

import uuid

from tortoise import fields, models


# ─────────────────────────────────────────────────────────────
# AccessSession: 액세스 JWT 세션 추적 테이블
#  - 로그인/리프레시 시 발급되는 Access 토큰의 jti를 서버에서 관리하여
#    강제 로그아웃(철회), 만료 확인 등을 즉시 반영하기 위한 용도
#  - 한 유저가 여러 디바이스/브라우저에서 갖는 동시 세션도 각각 저장
# ─────────────────────────────────────────────────────────────
class AccessSession(models.Model):
    # PK (UUIDv4). 레코드 자체의 식별자.
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    # Access JWT의 jti(고유 식별자). 서버에서 블랙리스트/철회 체크에 사용. 유니크.
    jti = fields.CharField(max_length=36, unique=True)
    # 세션이 생성된 클라이언트의 IP (IPv4/IPv6 혼용 대비 45자).
    ip_address = fields.CharField(max_length=45, null=True)
    # User-Agent 문자열(브라우저/앱 식별).
    user_agent = fields.CharField(max_length=255, null=True)
    # 이 세션(서버 관점)의 만료시각(UTC). Access 토큰 TTL과 동일하게 설정.
    expires_at = fields.DatetimeField()
    # 서버가 강제로 세션을 철회한 시각(로그아웃/보안차단 등). 없으면 아직 철회되지 않음.
    revoked_at = fields.DatetimeField(null=True)
    # 활성 여부 플래그. 만료/철회 시 False로 전환.
    is_active = fields.BooleanField(default=True)

    # 세션 소유자(User PK 문자열). FK 대신 문자열로 보관(경량/독립성 우선).
    user_id = fields.CharField(max_length=36)

    # 생성/수정 시각(UTC). 자동 기록.
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        # 실제 DB 테이블명. 기존 마이그레이션과 호환을 위해 "session" 유지.
        table = "session"


# ─────────────────────────────────────────────────────────────
# RefreshToken: 리프레시 토큰(원문은 저장하지 않고 해시만 저장) 관리 테이블
#  - 토큰 로테이션(1회용)과 재사용 감지, family 단위 전량 철회를 지원
# ─────────────────────────────────────────────────────────────
class RefreshToken(models.Model):
    # PK (UUIDv4)
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    # 같은 로그인 흐름(가족)의 식별자. 재사용 감지 시 family 전체 revoke에 사용.
    family_id = fields.CharField(max_length=36, index=True)
    # 리프레시 토큰의 JTI(고유 식별자). (원문이 아닌) 메타 차원의 ID. 유니크.
    jti = fields.CharField(max_length=36, unique=True)
    # 리프레시 토큰 원문에 대한 SHA-256 해시(PEPPER 포함). 원문은 절대 저장하지 않음.
    token_hash = fields.CharField(max_length=64, unique=True)
    # 활성 상태 플래그. 로테이션/철회되면 False.
    is_active = fields.BooleanField(default=True)
    # 토큰 자체의 만료시각(UTC).
    expires_at = fields.DatetimeField()
    # 서버가 토큰을 철회한 시각(재사용 감지/로그아웃 등).
    revoked_at = fields.DatetimeField(null=True)
    # 마지막 사용 시각(리프레시로 액세스 재발급에 성공한 시점 기록).
    last_used_at = fields.DatetimeField(null=True)

    # 생성 당시의 클라이언트 IP/UA(감사/추적용).
    ip_address = fields.CharField(max_length=45, null=True)
    user_agent = fields.CharField(max_length=255, null=True)

    # 소유자(User PK 문자열).
    user_id = fields.CharField(max_length=36)

    # 생성/수정 시각(UTC)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "refresh_tokens"
        # 조회 최적화 인덱스:
        # - family_id: 가족 단위 전량 철회/조회
        # - (user_id, is_active): 사용자별 활성 토큰 조회
        # - (family_id, is_active): 재사용 감지 후 가족 활성 토큰 일괄 철회
        indexes = (("family_id",), ("user_id", "is_active"), ("family_id", "is_active"))


# ─────────────────────────────────────────────────────────────
# ApiKey: 서버-투-서버/백오피스/자동화에 쓰이는 API 키 저장소
#  - 원문 키는 발급 시 1회만 반환하고, DB에는 해시만 저장하는 것이 일반적
#  - scopes(JSON 배열)로 권한 범위를 제한
# ─────────────────────────────────────────────────────────────
class ApiKey(models.Model):
    # PK (UUIDv4)
    id = fields.UUIDField(pk=True, default=uuid.uuid4)
    # API 키 원문에 대한 SHA-256 해시. 원문 키는 노출/저장 금지. 유니크.
    key_hash = fields.CharField(max_length=64, unique=True)
    # 허용 스코프 목록(JSON 배열). 예: ["models:write", "inference:run"]
    scopes: list[str] = fields.JSONField(null=False, default=list)
    # 만료시각(UTC). 없으면 무기한.
    expires_at = fields.DatetimeField(null=True)
    # 철회 여부. True면 무효 처리.
    is_revoked = fields.BooleanField(default=False)
    # 마지막 사용 시각. 요청 헤더의 ApiKey 인증이 성공할 때 갱신(베스트 에포트).
    last_used_at = fields.DatetimeField(null=True)

    # 소유자(User PK 문자열).
    user_id = fields.CharField(max_length=36)

    # 생성/수정 시각(UTC)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta:
        table = "api_keys"
        # 사용자별/철회여부 조합으로 자주 조회되므로 복합 인덱스
        indexes = (("user_id", "is_revoked"),)
