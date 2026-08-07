#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${REPO_ROOT:-$(dirname -- "${SCRIPT_DIR}")}"
SYNC_BRANCH="${SYNC_BRANCH:-$(git -C "${REPO_ROOT}" branch --show-current)}"
SMOKE_PYTHON="${SMOKE_PYTHON:-/data4/202520153huggingface/.venv/bin/python}"
DEBOUNCE_SECONDS="${DEBOUNCE_SECONDS:-30}"
INOTIFY_BIN="${INOTIFY_BIN:-${HOME}/.local/bin/inotifywait}"
CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
SYNC_CONFIG_DIR="${CONFIG_HOME}/llmservingops"
USER_UNIT_DIR="${CONFIG_HOME}/systemd/user"
ENV_FILE="${SYNC_CONFIG_DIR}/auto-sync.env"
UNIT_SOURCE="${SCRIPT_DIR}/systemd/llmservingops-auto-sync.service"
UNIT_TARGET="${USER_UNIT_DIR}/llmservingops-auto-sync.service"

if [[ ! -x "${INOTIFY_BIN}" ]]; then
  printf 'inotifywait 실행 파일이 없습니다: %s\n' "${INOTIFY_BIN}" >&2
  exit 1
fi
if [[ ! -x "${SMOKE_PYTHON}" ]]; then
  printf 'Smoke 테스트 Python이 없습니다: %s\n' "${SMOKE_PYTHON}" >&2
  exit 1
fi

install -d -m 0700 "${SYNC_CONFIG_DIR}"
install -d -m 0755 "${USER_UNIT_DIR}"

umask 077
{
  printf 'REPO_ROOT=%s\n' "${REPO_ROOT}"
  printf 'SYNC_BRANCH=%s\n' "${SYNC_BRANCH}"
  printf 'REMOTE_NAME=origin\n'
  printf 'SMOKE_PYTHON=%s\n' "${SMOKE_PYTHON}"
  printf 'DEBOUNCE_SECONDS=%s\n' "${DEBOUNCE_SECONDS}"
  printf 'INOTIFY_BIN=%s\n' "${INOTIFY_BIN}"
  printf 'PATH=%s\n' "${HOME}/.local/bin:/usr/local/bin:/usr/bin:/bin"
} >"${ENV_FILE}"
chmod 0600 "${ENV_FILE}"
install -m 0644 "${UNIT_SOURCE}" "${UNIT_TARGET}"

systemctl --user daemon-reload
systemctl --user enable --now llmservingops-auto-sync.service
systemctl --user --no-pager --full status llmservingops-auto-sync.service
