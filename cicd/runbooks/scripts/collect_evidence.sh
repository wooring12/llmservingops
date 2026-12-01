#!/usr/bin/env bash
set -eu

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
timestamp="$(date +%Y%m%d_%H%M%S)"
output_dir="${project_root}/08_evidence/new_run/${timestamp}"

mkdir -p "$output_dir"

kubectl config current-context > "${output_dir}/kubectl_context.txt"
kubectl get nodes -o wide > "${output_dir}/nodes.txt"
kubectl get namespace airnd-dev airnd-prod --show-labels > "${output_dir}/namespaces.txt"

for namespace in airnd-dev airnd-prod; do
  kubectl get deployment,pod,service,endpointslice,networkpolicy,role,rolebinding \
    -n "$namespace" -o wide > "${output_dir}/${namespace}_resources.txt" 2>&1 || true
  kubectl get events -n "$namespace" --sort-by=.lastTimestamp \
    > "${output_dir}/${namespace}_events.txt" 2>&1 || true
  kubectl get deployment -n "$namespace" -o yaml \
    > "${output_dir}/${namespace}_deployments.yaml" 2>&1 || true
done

kubectl get application airnd-dev airnd-prod -n argocd -o json \
  > "${output_dir}/argocd_applications.json" 2>&1 || true

kubectl auth can-i get pods -n airnd-dev \
  --as=test-user --as-group=airnd-dev-users \
  > "${output_dir}/rbac_dev_get_pods.txt" 2>&1 || true

kubectl auth can-i get secrets -n airnd-prod \
  --as=test-user --as-group=airnd-prod-viewers \
  > "${output_dir}/rbac_prod_get_secrets.txt" 2>&1 || true

printf '%s\n' "$output_dir"
