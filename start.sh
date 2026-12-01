#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

PORT="${1:-8000}"

PYCMD=""
if command -v python3 >/dev/null 2>&1; then PYCMD="python3"; fi
if [ -z "$PYCMD" ] && command -v python >/dev/null 2>&1; then PYCMD="python"; fi
if [ -z "$PYCMD" ]; then
  echo "[ERROR] Python3 not found. Please install Python 3.12+."
  exit 1
fi

if [ ! -d ".venv" ]; then
  echo "[1/3] Creating virtual environment..."
  $PYCMD -m venv .venv
fi

echo "[2/3] Installing dependencies..."
.venv/bin/python -m pip install -q --disable-pip-version-check \
  -i https://pypi.tuna.tsinghua.edu.cn/simple -r backend/requirements.txt \
  || .venv/bin/python -m pip install --disable-pip-version-check -r backend/requirements.txt

echo "[3/3] Starting server..."
echo "    Web : http://127.0.0.1:${PORT}"
echo "    Docs: http://127.0.0.1:${PORT}/docs"
echo "    Demo account: demo / demo123"
cd backend
exec ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT"