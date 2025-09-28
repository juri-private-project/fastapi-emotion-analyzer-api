#!/bin/sh
set -e

APP_DIR=/app
VENV_DIR=${APP_DIR}/.venv
PY_BIN=python3.12

# 1) .venv 없으면 만들기
if [ ! -d "${VENV_DIR}" ]; then
  echo "[entrypoint] create venv at ${VENV_DIR}"
  ${PY_BIN} -m venv "${VENV_DIR}"
fi

# 2) 깨진 venv(심볼릭 파괴/버전 불일치)면 '디렉터리 자체'를 지우지 말고 '내용만' 초기화
if [ ! -x "${VENV_DIR}/bin/python" ]; then
  echo "[entrypoint] broken venv detected. cleaning contents..."
  find "${VENV_DIR}" -mindepth 1 -delete
  ${PY_BIN} -m venv "${VENV_DIR}"
fi

# (필요시) 마이그레이션 수행 (aerich 등)
# aerich 초기화 (한 번만)
if [ ! -f "migrations/aerich.ini" ]; then
  uv run aerich init -t app.core.config.TORTOISE_ORM
fi

if [ ! -d "migrations/models" ] || [ -z "$(ls -A migrations/models 2>/dev/null || true)" ]; then
  uv run aerich init-db
fi

uv run aerich migrate || true
uv run aerich upgrade || true

# FastAPI 앱 실행 (개발용 --reload 포함)
# app.main:app 에서 app.main은 위치를, :app은 main.py의 FastAPI 인스턴스 이름
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
