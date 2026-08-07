#!/usr/bin/env bash
set -euo pipefail

VLLM_BASE_URL="${VLLM_BASE_URL:-http://GPU_SERVER_IP:8000}"
VLLM_MODEL="${VLLM_MODEL:-openai/gpt-oss-120b}"
HOST_PORT="${HOST_PORT:-8080}"
RESULT_HOST_DIR="${RESULT_HOST_DIR:-/data/slm-smoke-results}"

mkdir -p "$RESULT_HOST_DIR"

docker rm -f slm-smoke-test-api >/dev/null 2>&1 || true
docker run -d \
  --name slm-smoke-test-api \
  -p "${HOST_PORT}:8080" \
  -e VLLM_BASE_URL="$VLLM_BASE_URL" \
  -e VLLM_MODEL="$VLLM_MODEL" \
  -e RESULT_DIR=/app/results \
  -v "${RESULT_HOST_DIR}:/app/results" \
  slm-smoke-test-api:0.3-vllm-dynamic-pip-removed

echo "Smoke Test API: http://localhost:${HOST_PORT}"
