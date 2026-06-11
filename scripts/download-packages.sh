#!/usr/bin/env bash
# Baixa wheels Linux (cp312) para build Docker offline.
# Execute na raiz do projeto: ./scripts/download-packages.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/packages"

mkdir -p "$DEST"

echo "Baixando dependencias para $DEST ..."
echo "(wheels manylinux cp312 — usados pelo Dockerfile)"

python3 -m pip download \
    --dest "$DEST" \
    --platform manylinux_2_28_x86_64 \
    --python-version 312 \
    --implementation cp \
    --abi cp312 \
    --only-binary=:all: \
    psycopg2-binary \
    "fastapi>=0.110" \
    "uvicorn[standard]>=0.27" \
    toto-2

COUNT="$(find "$DEST" -maxdepth 1 -name '*.whl' | wc -l | tr -d ' ')"
echo ""
echo "Concluido: $COUNT wheels em packages/"
echo "Proximo passo: docker compose up --build"
