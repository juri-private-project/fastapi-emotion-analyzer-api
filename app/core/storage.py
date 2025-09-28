# app/core/storage.py
from __future__ import annotations

import os
from typing import Any

import boto3  # type: ignore[import-untyped]
from botocore.client import Config  # type: ignore[import-untyped]

S3_ENDPOINT_URL = os.getenv("S3_ENDPOINT_URL", "http://127.0.0.1:9000")
S3_REGION = os.getenv("S3_REGION", "us-east-1")
S3_ACCESS_KEY_ID = os.getenv("S3_ACCESS_KEY_ID", "minioadmin")
S3_SECRET_ACCESS_KEY = os.getenv("S3_SECRET_ACCESS_KEY", "minioadmin")
S3_BUCKET = os.getenv("S3_BUCKET", "flueman-dev")
STORAGE_PROVIDER = os.getenv("STORAGE_PROVIDER", "minio")  # minio|s3


def get_s3_client():
    # MinIO 호환 설정
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT_URL,
        aws_access_key_id=S3_ACCESS_KEY_ID,
        aws_secret_access_key=S3_SECRET_ACCESS_KEY,
        region_name=S3_REGION,
        Config=Config(signature_version="s3v4"),
    )


def create_presign_put_url(
    *, key: str, content_type: str, expires_seconds: int = 3600
) -> dict[str, Any]:
    client = get_s3_client()
    url = client.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": S3_BUCKET, "Key": key, "ContentType": content_type},
        ExpiresIn=expires_seconds,
    )
    return {
        "url": url,
        "method": "PUT",
        "headers": {"Content-Type": content_type},
        "bucket": S3_BUCKET,
        "key": key,
        "expires_in": expires_seconds,
    }
