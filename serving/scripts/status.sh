#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/../docker-compose.yml"

echo "=== Central Model Serving Status ==="
docker compose -f "${COMPOSE_FILE}" ps

echo ""
echo "=== Model Endpoint Verification ==="
curl -s -m 5 http://127.0.0.1:8100/v1/models || echo "vLLM server not responding yet"

echo ""
echo "=== GPU Memory Usage ==="
nvidia-smi --query-gpu=index,name,memory.used,memory.total,utilization.gpu --format=csv
