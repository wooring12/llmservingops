#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
BASE_DIR="${SLM_GPU_WORKSPACE:-$(dirname -- "${SCRIPT_DIR}")}"
REBASE_DIR="${SCRIPT_DIR}"
TAR_DIR="${SLM_GPU_TAR_DIR:-${BASE_DIR}/images/tars}"
CONTEXT_DIR="${SLM_GPU_WORK_DIR:-${BASE_DIR}/.build-work}/contexts"

mkdir -p "${CONTEXT_DIR}" "${TAR_DIR}"

extract_rootfs() {
  local src_tar="$1"
  local out_dir="$2"
  mkdir -p "${out_dir}/rootfs"
  tar xOf "${src_tar}" manifest.json > "${out_dir}/manifest.json"
  jq -r '.[0].Layers[]' "${out_dir}/manifest.json" | while read -r layer; do
    tar xOf "${src_tar}" "${layer}" | tar -C "${out_dir}/rootfs" -xf -
  done
}

build_one() {
  local component="$1"
  local src_tar="$2"
  local dockerfile="$3"
  local image_ref="$4"
  local out_tar="$5"

  local ctx="${CONTEXT_DIR}/${component}"
  mkdir -p "${ctx}"
  extract_rootfs "${src_tar}" "${ctx}"
  cp "${REBASE_DIR}/${dockerfile}" "${ctx}/Dockerfile"

  docker build -t "${image_ref}" "${ctx}"
  docker save "${image_ref}" -o "${out_tar}"
  sha256sum "${out_tar}" > "${out_tar}.sha256"
}

build_one \
  "container-toolkit" \
  "${TAR_DIR}/nvcr.io_nvidia_k8s_container-toolkit__v1.19.1.tar" \
  "Dockerfile.rocky98-container-toolkit" \
  "rocky98-container-toolkit:v1.19.1-repack" \
  "${TAR_DIR}/rocky98-container-toolkit__v1.19.1-repack.tar"

build_one \
  "k8s-device-plugin" \
  "${TAR_DIR}/nvcr.io_nvidia_k8s-device-plugin__v0.19.3.tar" \
  "Dockerfile.rocky98-k8s-device-plugin" \
  "rocky98-k8s-device-plugin:v0.19.3-repack" \
  "${TAR_DIR}/rocky98-k8s-device-plugin__v0.19.3-repack.tar"

build_one \
  "node-feature-discovery" \
  "${TAR_DIR}/registry.k8s.io_nfd_node-feature-discovery__v0.18.3.tar" \
  "Dockerfile.rocky98-node-feature-discovery" \
  "rocky98-node-feature-discovery:v0.18.3-repack" \
  "${TAR_DIR}/rocky98-node-feature-discovery__v0.18.3-repack.tar"

build_one \
  "k8s-mig-manager" \
  "${TAR_DIR}/nvcr.io_nvidia_cloud-native_k8s-mig-manager__v0.14.2.tar" \
  "Dockerfile.rocky98-k8s-mig-manager" \
  "rocky98-k8s-mig-manager:v0.14.2-repack" \
  "${TAR_DIR}/rocky98-k8s-mig-manager__v0.14.2-repack.tar"

echo "Rocky 9.8 required component repackaging complete."
