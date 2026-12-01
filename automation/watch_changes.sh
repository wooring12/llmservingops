#!/usr/bin/env bash
set -Eeuo pipefail

log() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S %Z')" "$*"
}

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${REPO_ROOT:-$(dirname -- "${SCRIPT_DIR}")}"
DEBOUNCE_SECONDS="${DEBOUNCE_SECONDS:-30}"
INOTIFY_BIN="${INOTIFY_BIN:-${HOME}/.local/bin/inotifywait}"
SYNC_COMMAND="${REPO_ROOT}/automation/auto_sync_once.sh"
EXCLUDE_REGEX='(^|/)(\.git|__pycache__|\.pytest_cache|\.build-work|results)(/|$)|\.(pyc|pyo|swp|tmp)$|~$'

if [[ ! -x "${INOTIFY_BIN}" ]]; then
  log "inotifywait 실행 파일이 없습니다: ${INOTIFY_BIN}"
  exit 1
fi
if [[ ! -x "${SYNC_COMMAND}" ]]; then
  log "자동 동기화 실행 파일이 없습니다: ${SYNC_COMMAND}"
  exit 1
fi

log "감시를 시작합니다: repo=${REPO_ROOT}, branch=${SYNC_BRANCH:-agent/import-servingops}, debounce=${DEBOUNCE_SECONDS}s"

if ! "${SYNC_COMMAND}"; then
  log "시작 시점 동기화가 실패했습니다. 다음 파일 변경을 기다립니다."
fi

while true; do
  changed_path="$(
    "${INOTIFY_BIN}" -q -r \
      -e close_write,create,delete,move \
      --format '%w%f' \
      --exclude "${EXCLUDE_REGEX}" \
      "${REPO_ROOT}"
  )"
  log "변경 감지: ${changed_path}; ${DEBOUNCE_SECONDS}초 동안 추가 변경을 모읍니다."
  sleep "${DEBOUNCE_SECONDS}"

  if ! "${SYNC_COMMAND}"; then
    log "검증 또는 Push가 실패했습니다. 파일을 수정하면 다시 시도합니다."
    continue
  fi

  while [[ -n "$(git -C "${REPO_ROOT}" status --porcelain --untracked-files=all)" ]]; do
    log "동기화 중 추가 변경이 확인되어 다시 모읍니다."
    sleep "${DEBOUNCE_SECONDS}"
    if ! "${SYNC_COMMAND}"; then
      log "추가 변경 동기화가 실패했습니다. 파일을 수정하면 다시 시도합니다."
      break
    fi
  done
done
