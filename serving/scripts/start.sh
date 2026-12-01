#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/../docker-compose.yml"

echo "Starting Central vLLM Serving (GPU 0: Qwen/Qwen3-8B)..."
docker compose -f "${COMPOSE_FILE}" up -d
echo "Container started. Run '${SCRIPT_DIR}/status.sh' or 'docker logs -f shared-vllm-qwen' to monitor startup."
