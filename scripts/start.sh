#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_NAME="${IMAGE_NAME:-workforce-app}"
CONTAINER_NAME="${CONTAINER_NAME:-workforce-app}"
PORT="${PORT:-8000}"

cd "$ROOT_DIR"

if docker ps -a --format '{{.Names}}' | grep -Fxq "$CONTAINER_NAME"; then
  docker rm -f "$CONTAINER_NAME" >/dev/null
fi

docker build -t "$IMAGE_NAME" .
docker run -d --name "$CONTAINER_NAME" -p "${PORT}:8000" --env-file .env "$IMAGE_NAME" >/dev/null

echo "App running at http://localhost:${PORT}"
