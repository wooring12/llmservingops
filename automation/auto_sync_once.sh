#!/usr/bin/env bash
set -Eeuo pipefail

log() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S %Z')" "$*"
}

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="${REPO_ROOT:-$(dirname -- "${SCRIPT_DIR}")}"
SYNC_BRANCH="${SYNC_BRANCH:-agent/import-servingops}"
REMOTE_NAME="${REMOTE_NAME:-origin}"
SMOKE_PYTHON="${SMOKE_PYTHON:-python3}"
LOCK_FILE="${AUTO_SYNC_LOCK_FILE:-${XDG_RUNTIME_DIR:-/tmp}/llmservingops-auto-sync.lock}"

ALLOWED_PATHS=(
  .gitignore
  README.md
  SECURITY.md
  docs
  platform
  smoke
  cicd
  airgap
  security
  evidence
  automation
)

exec 9>"${LOCK_FILE}"
if ! flock -n 9; then
  log "다른 자동 동기화가 실행 중이므로 이번 실행을 건너뜁니다."
  exit 0
fi

cd "${REPO_ROOT}"

if [[ "$(git rev-parse --show-toplevel)" != "${REPO_ROOT}" ]]; then
  log "REPO_ROOT가 Git 저장소 루트가 아닙니다: ${REPO_ROOT}"
  exit 1
fi

current_branch="$(git branch --show-current)"
if [[ "${current_branch}" != "${SYNC_BRANCH}" ]]; then
  log "현재 브랜치 ${current_branch}가 자동 동기화 브랜치 ${SYNC_BRANCH}와 다릅니다."
  exit 1
fi

git_dir="$(git rev-parse --git-dir)"
for operation_marker in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD; do
  if git rev-parse -q --verify "${operation_marker}" >/dev/null; then
    log "진행 중인 Git 작업 ${operation_marker}이 있어 중단합니다."
    exit 1
  fi
done
if [[ -d "${git_dir}/rebase-merge" || -d "${git_dir}/rebase-apply" ]]; then
  log "진행 중인 rebase가 있어 중단합니다."
  exit 1
fi

if ! git diff --cached --quiet; then
  log "사용자가 이미 Stage한 변경이 있어 자동 동기화가 건드리지 않습니다."
  exit 1
fi

git fetch --quiet "${REMOTE_NAME}" "${SYNC_BRANCH}"
read -r local_ahead remote_ahead < <(
  git rev-list --left-right --count "${SYNC_BRANCH}...${REMOTE_NAME}/${SYNC_BRANCH}"
)
if (( remote_ahead > 0 )); then
  log "원격 브랜치가 ${remote_ahead}개 커밋 앞서 있어 자동 병합하지 않습니다."
  exit 1
fi

changed_paths_file="$(mktemp)"
temp_dirs=()
staged_by_script=0

cleanup() {
  cleanup_status=$?
  if (( cleanup_status != 0 && staged_by_script == 1 )); then
    git restore --staged -- "${ALLOWED_PATHS[@]}" >/dev/null 2>&1 || true
  fi
  if [[ "${changed_paths_file}" == /tmp/* && -f "${changed_paths_file}" ]]; then
    rm -f -- "${changed_paths_file}"
  fi
  for temp_dir in "${temp_dirs[@]}"; do
    if [[ "${temp_dir}" == /tmp/* && -d "${temp_dir}" ]]; then
      rm -rf -- "${temp_dir}"
    fi
  done
  exit "${cleanup_status}"
}
trap cleanup EXIT

git diff --name-only -z >"${changed_paths_file}"
git ls-files --others --exclude-standard -z >>"${changed_paths_file}"

if [[ ! -s "${changed_paths_file}" ]]; then
  if (( local_ahead > 0 )); then
    log "Push되지 않은 로컬 커밋 ${local_ahead}개를 원격에 전송합니다."
    git push "${REMOTE_NAME}" "${SYNC_BRANCH}"
  else
    log "동기화할 변경이 없습니다."
  fi
  exit 0
fi

unsafe_paths=()
while IFS= read -r -d '' changed_path; do
  case "${changed_path}" in
    .gitignore|README.md|SECURITY.md|docs/*|platform/*|smoke/*|cicd/*|airgap/*|security/*|evidence/*|automation/*)
      ;;
    *)
      unsafe_paths+=("${changed_path}")
      ;;
  esac
done <"${changed_paths_file}"

if (( ${#unsafe_paths[@]} > 0 )); then
  log "허용 목록 밖의 변경이 있어 중단합니다:"
  printf '  - %s\n' "${unsafe_paths[@]}"
  exit 1
fi

git add -A -- "${ALLOWED_PATHS[@]}"
staged_by_script=1

if git diff --cached --quiet; then
  log "Stage할 유효한 변경이 없습니다."
  exit 0
fi

scan_failed=0
credential_patterns=(
  'gh[pousr]_[A-Za-z0-9]{30,}'
  'github_pat_[A-Za-z0-9_]{40,}'
  'AKIA[0-9A-Z]{16}'
  'ASIA[0-9A-Z]{16}'
  'BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY'
  'xox[baprs]-[A-Za-z0-9-]{10,}'
  'AIza[0-9A-Za-z_-]{30,}'
  'sk-[A-Za-z0-9]{20,}'
)
for credential_pattern in "${credential_patterns[@]}"; do
  if git grep --cached -n -E "${credential_pattern}" -- .; then
    scan_failed=1
  fi
done
if (( scan_failed != 0 )); then
  log "Credential 패턴이 발견되어 Push를 중단합니다."
  exit 1
fi

large_file_failed=0
while IFS= read -r -d '' staged_path; do
  if [[ -f "${staged_path}" ]]; then
    staged_size="$(stat -c '%s' -- "${staged_path}")"
    if (( staged_size > 52428800 )); then
      log "50 MiB를 초과한 파일입니다: ${staged_path} (${staged_size} bytes)"
      large_file_failed=1
    fi
  fi
done < <(git diff --cached --name-only --diff-filter=ACMR -z)
if (( large_file_failed != 0 )); then
  exit 1
fi

git diff --cached --check

while IFS= read -r -d '' shell_file; do
  bash -n "${shell_file}"
done < <(git ls-files -z '*.sh')

python3 - <<'PY'
from pathlib import Path

for name in (
    "platform/gpu-platform/build/manual_repack_required_rocky98_components.py",
    "smoke/app/app/main.py",
    "smoke/app/tests/test_build_metadata.py",
):
    source = Path(name).read_text(encoding="utf-8")
    compile(source, name, "exec")
print("PYTHON_SYNTAX_OK")
PY

test_result_dir="$(mktemp -d)"
temp_dirs+=("${test_result_dir}")
RESULT_DIR="${test_result_dir}" \
PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="${REPO_ROOT}/smoke/app" \
"${SMOKE_PYTHON}" -m unittest discover -s smoke/app/tests -v

validation_dir="$(mktemp -d)"
temp_dirs+=("${validation_dir}")
kubectl kustomize platform/litellm/fallback-reference >"${validation_dir}/litellm.yaml"
kubectl apply --dry-run=client -f "${validation_dir}/litellm.yaml" >/dev/null
kubectl kustomize cicd/gitops/overlays/airnd-dev >"${validation_dir}/dev.yaml"
kubectl apply --dry-run=client -f "${validation_dir}/dev.yaml" >/dev/null
kubectl kustomize cicd/gitops/overlays/airnd-prod >"${validation_dir}/prod.yaml"
kubectl apply --dry-run=client -f "${validation_dir}/prod.yaml" >/dev/null
kubectl apply --dry-run=client \
  -f platform/kserve/labs/three-model-smoke/namespaces.yaml \
  -f platform/kserve/labs/three-model-smoke/models.yaml \
  -f platform/kserve/labs/three-model-smoke/smoke.yaml >/dev/null
kubectl apply --dry-run=client -f platform/kserve/labs/lifecycle-smoke >/dev/null

python3 - <<'PY'
from pathlib import Path
import re

root = Path(".").resolve()
missing = []
for document in root.rglob("*.md"):
    if ".git" in document.parts:
        continue
    text = document.read_text(encoding="utf-8")
    for target in re.findall(r"!?\[[^\]]*\]\(([^)]+)\)", text):
        target = target.strip().strip("<>")
        if not target or target.startswith(("#", "http://", "https://", "mailto:")):
            continue
        path_part = target.split("#", 1)[0]
        if not (document.parent / path_part).exists():
            missing.append(f"{document.relative_to(root)} -> {target}")
if missing:
    raise SystemExit("\n".join(missing))
print("MARKDOWN_RELATIVE_LINKS_OK")
PY

commit_timestamp="$(date '+%Y-%m-%d %H:%M:%S %Z')"
git commit -m "chore(sync): auto-sync ${commit_timestamp}"
staged_by_script=0
git push "${REMOTE_NAME}" "${SYNC_BRANCH}"
log "검증, 자동 커밋과 Push를 완료했습니다."
