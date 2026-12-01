#!/usr/bin/env bash
set -u

failures=0
project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$project_root"

pass() {
  printf 'PASS  %s\n' "$1"
}

warn() {
  printf 'WARN  %s\n' "$1"
}

fail() {
  printf 'FAIL  %s\n' "$1"
  failures=$((failures + 1))
}

check_command() {
  if command -v "$1" >/dev/null 2>&1; then
    pass "command: $1"
  else
    fail "missing command: $1"
  fi
}

for command_name in kubectl git curl kustomize trivy skopeo docker; do
  check_command "$command_name"
done

if kubectl cluster-info >/dev/null 2>&1; then
  pass "Kubernetes API reachable"
else
  fail "Kubernetes API unreachable"
fi

for namespace in airnd-dev airnd-prod argocd; do
  if kubectl get namespace "$namespace" >/dev/null 2>&1; then
    pass "namespace exists: $namespace"
  else
    warn "namespace not created yet: $namespace"
  fi
done

if kubectl api-resources | grep -q '^applications[[:space:]]'; then
  pass "Argo CD Application CRD available"
else
  fail "Argo CD Application CRD unavailable"
fi

if kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"="}{.status.allocatable.nvidia\\.com/gpu}{"\n"}{end}' |
  grep -Eq '=[1-9][0-9]*$'; then
  pass "at least one node has allocatable GPU"
else
  warn "no allocatable GPU detected; Smoke API itself can still run"
fi

if rg -n 'registry\.example\.invalid|replace-before|replace-after' \
  02_gitops_repo 04_argocd >/dev/null 2>&1; then
  warn "replacement values remain in GitOps or Argo CD manifests"
else
  pass "no obvious GitOps replacement values"
fi

if [ "$failures" -eq 0 ]; then
  printf 'RESULT PASS with possible warnings\n'
  exit 0
fi

printf 'RESULT FAIL count=%s\n' "$failures"
exit 1
