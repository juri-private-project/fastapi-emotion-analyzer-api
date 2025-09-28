# app/core/storage.py
from __future__ import annotations

from functools import lru_cache
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.client import Config  # type: ignore[import-untyped]

from app.core.config import settings

S3_ENDPOINT_URL = settings.S3_ENDPOINT_URL
S3_REGION = settings.S3_REGION
S3_ACCESS_KEY_ID = settings.S3_ACCESS_KEY_ID
S3_SECRET_ACCESS_KEY = settings.S3_SECRET_ACCESS_KEY
S3_BUCKET = settings.S3_BUCKET
STORAGE_PROVIDER = settings.STORAGE_PROVIDER  # "minio" | "s3"


@lru_cache(maxsize=1)
def get_s3_client():
    """
    S3/MinIO 클라이언트(싱글톤).
    - MinIO 호환을 위해 signature_version="s3v4" 고정.
    - 동일 프로세스 내 재사용(연결 수/리소스 절약).
    """
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT_URL,  # MinIO면 http://minio:9000 등
        aws_access_key_id=S3_ACCESS_KEY_ID,
        aws_secret_access_key=S3_SECRET_ACCESS_KEY,
        region_name=S3_REGION,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
        ),
    )


def _normalize_content_type(ct: str | None) -> str:
    """빈 값/공백은 안전한 기본값으로 대체."""
    ct = (ct or "").strip()
    return ct if ct else "application/octet-stream"


def _normalize_expires(sec: int | None) -> int:
    """
    Presign 만료초 가드:
    - 최소 1초, 최대 7일(604800초)로 clamp
    """
    if sec is None:
        return 3600
    if sec < 1:
        return 1
    if sec > 60 * 60 * 24 * 7:
        return 60 * 60 * 24 * 7
    return sec


def create_presign_put_url(
    *,
    key: str,
    content_type: str,
    expires_seconds: int = 3600,
) -> dict[str, Any]:
    """
    S3/MinIO용 Presigned PUT URL 생성.
    프런트는 반환된 url/method/headers로 바로 업로드 가능.

    반환 필드:
    - url: 서명된 PUT URL
    - method: "PUT"
    - headers: 업로드 시 반드시 포함할 헤더(현재 Content-Type)
    - bucket/key/expires_in: 진단/로그용 메타
    """
    print(
        f"Creating presigned PUT URL2: key={key}, content_type={content_type}, expires_in={expires_seconds}"
    )
    client = get_s3_client()
    ct = _normalize_content_type(content_type)
    exp = _normalize_expires(expires_seconds)
    print(f"Creating presigned PUT URL1: key={key}, content_type={ct}, expires_in={exp}")
    url = client.generate_presigned_url(
        ClientMethod="put_object",
        Params={
            "Bucket": S3_BUCKET,
            "Key": key,
            "ContentType": ct,
            # 필요 시 서버사이드 암호화, ACL 등 옵션 추가 가능
            # "ACL": "private",
            # "ServerSideEncryption": "AES256",
        },
        ExpiresIn=exp,
    )
    return {
        "url": url,
        "method": "PUT",
        "headers": {"Content-Type": ct},
        "bucket": S3_BUCKET,
        "key": key,
        "expires_in": exp,
        "provider": STORAGE_PROVIDER,
        "endpoint": S3_ENDPOINT_URL,
    }


def create_presign_get_url(
    *,
    key: str,
    expires_seconds: int = 3600,
    response_content_type: str | None = None,
    response_filename: str | None = None,
) -> dict[str, Any]:
    """
    다운로드용 Presigned GET URL 생성(선택: Content-Type/파일명 힌트).
    - 이미지/파일 미리보기/다운로드에 사용.
    """
    client = get_s3_client()
    exp = _normalize_expires(expires_seconds)

    params: dict[str, Any] = {"Bucket": S3_BUCKET, "Key": key}
    if response_content_type:
        params["ResponseContentType"] = _normalize_content_type(response_content_type)
    if response_filename:
        # 브라우저 다운로드 파일명 힌트
        params["ResponseContentDisposition"] = f'attachment; filename="{response_filename}"'

    url = client.generate_presigned_url(
        ClientMethod="get_object",
        Params=params,
        ExpiresIn=exp,
    )
    return {
        "url": url,
        "method": "GET",
        "headers": {},
        "bucket": S3_BUCKET,
        "key": key,
        "expires_in": exp,
        "provider": STORAGE_PROVIDER,
        "endpoint": S3_ENDPOINT_URL,
    }
