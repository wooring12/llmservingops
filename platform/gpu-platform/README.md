# Rocky 9.8 기준 NVIDIA GPU Operator 폐쇄망 반입 묶음

## 결론

GPU Operator 전체를 폐쇄망 반입할 수 있게 Helm chart, Operator 관련 이미지 tar, values 템플릿, Harbor 적재 스크립트를 준비함. 추가 요구에 따라 GPU Operator 본체 이미지는 Rocky Linux 9.8 기반으로 재패키징함.

Rocky 9.8과 직접 맞물리는 핵심 이미지는 드라이버 컨테이너와 Operator 본체 이미지임. 이번 묶음에는 `nvcr.io/nvidia/driver:580.167.08-rhel9.8`과 `rocky98-gpu-operator:v26.3.3-repack`을 포함함. 드라이버 컨테이너는 RHEL 9.8 기반이고, 재패키징 Operator는 Rocky Linux 9.8 기반임.

단, `device-plugin`, `container-toolkit`, `dcgm-exporter`, `mig-manager` 등 Operator operand 이미지는 아직 NVIDIA 공식 이미지 기반임. 일부는 distroless/Debian 계열임. 이번 전환 범위는 GPU Operator controller/validator 이미지임.

## 산출 위치

```text
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/
├── charts/
│   ├── gpu-operator-v26.3.3.tgz
│   └── gpu-operator-v26.3.3.tgz.sha256
├── images/
│   ├── operator_images_full_default_with_driver.txt
│   ├── operator_images_host_driver_minimal.txt
│   ├── operator_images_host_driver_operator_toolkit.txt
│   ├── operator_images_optional_disabled.txt
│   ├── operator_images_harbor_map.csv
│   └── tars/
├── values/
│   ├── values-rocky98-host-driver-host-toolkit.yaml
│   ├── values-rocky98-host-driver-operator-toolkit.yaml
│   └── values-rocky98-managed-driver-template.yaml
├── scripts/
│   ├── 01_login_ngc.sh
│   ├── 02_pull_and_save_operator_images.sh
│   ├── 03_load_tag_push_to_harbor.sh
│   ├── 04_install_gpu_operator_host_driver.sh
│   └── 05_verify_gpu_operator.sh
├── reports/
│   ├── image_os_release_probe.tsv
│   ├── operator_image_tar_sizes.tsv
│   ├── pull_save_status.tsv
│   ├── tar_sha256_verify.log
│   └── bundle_sha256_verify.log
└── SHA256SUMS.txt
```

## 포함 이미지

| 구분 | 이미지 | 용도 | 비고 |
|---|---|---|---|
| Operator | `rocky98-gpu-operator:v26.3.3-repack` | GPU Operator controller/validator | Rocky 9.8 재패키징 이미지 |
| Driver | `nvcr.io/nvidia/driver:580.167.08-rhel9.8` | Rocky/RHEL 9.8 GPU 노드 드라이버 컨테이너 | `/etc/os-release` 기준 RHEL 9.8 확인 |
| Driver Manager | `nvcr.io/nvidia/cloud-native/k8s-driver-manager:v0.11.0` | Operator-managed driver/vfio/vgpu 관리 | 드라이버까지 Operator가 관리할 때 중요 |
| Toolkit | `nvcr.io/nvidia/k8s/container-toolkit:v1.19.1` | containerd/CRI-O GPU 런타임 연동 | 호스트에 toolkit 있으면 비활성 가능 |
| Device Plugin | `nvcr.io/nvidia/k8s-device-plugin:v0.19.3` | `nvidia.com/gpu` 리소스 노출 | vLLM GPU 스케줄링 핵심 |
| DCGM Exporter | `nvcr.io/nvidia/k8s/dcgm-exporter:4.5.3-4.8.2-distroless` | GPU 메트릭 수집 | 운영 관측용 |
| MIG Manager | `nvcr.io/nvidia/cloud-native/k8s-mig-manager:v0.14.2` | MIG 구성 관리 | MIG 미사용 시 all-disabled |
| vGPU Device Manager | `nvcr.io/nvidia/cloud-native/vgpu-device-manager:v0.4.2` | vGPU 구성 | 일반 H200 vLLM이면 보통 불필요 |
| KubeVirt Plugin | `nvcr.io/nvidia/kubevirt-gpu-device-plugin:v1.5.0` | KubeVirt GPU passthrough | 일반 vLLM이면 비활성 |
| Sandbox Plugin | `nvcr.io/nvidia/cloud-native/nvidia-sandbox-device-plugin:v0.0.3` | Kata sandbox GPU | 일반 vLLM이면 비활성 |
| CC Manager | `nvcr.io/nvidia/cloud-native/k8s-cc-manager:v0.4.0` | Confidential Computing | 일반 vLLM이면 비활성 |
| NFD | `registry.k8s.io/nfd/node-feature-discovery:v0.18.3` | GPU 노드 라벨 감지 | GPU Operator dependency |

최종 반입 tar 용량은 약 `3.02 GiB`임.

Rocky 재패키징 Operator 이미지에 대해 Trivy를 수행한 결과는 다음과 같음.

| 이미지 | Critical | High | Medium | Low | Unknown | SBOM |
|---|---:|---:|---:|---:|---:|---|
| `rocky98-gpu-operator:v26.3.3-repack` | 0 | 3 | 6 | 0 | 4 | `reports/sbom/rocky98-gpu-operator_v26.3.3-repack.cdx.json` |

## values 선택 기준

| 파일 | 언제 사용 | 판단 |
|---|---|---|
| `values-rocky98-host-driver-host-toolkit.yaml` | GPU 노드에 NVIDIA Driver와 Container Toolkit이 이미 설치되어 있음 | 가장 단순하고 폐쇄망에서 성공 가능성이 높음 |
| `values-rocky98-host-driver-operator-toolkit.yaml` | Driver는 호스트 설치, Toolkit은 Operator가 관리 | 중간안 |
| `values-rocky98-managed-driver-template.yaml` | Operator가 Driver까지 설치 | Rocky 9.8 repo mirror와 driver 컨테이너 검증 필요 |

vLLM 서빙 목적이면 첫 번째 구성이 가장 현실적임. `nvidia-smi`가 GPU 노드에서 동작하고, container runtime이 GPU를 컨테이너에 넘길 수 있으면 Operator는 주로 device-plugin, NFD, DCGM 계층을 담당하면 됨.

## 폐쇄망 반입 순서

1. 외부망에서 이 디렉토리 전체를 외장하드에 복사함.
2. 폐쇄망 Harbor 서버 또는 레지스트리 작업 서버에 복사함.
3. 이미지 tar를 `docker load`함.
4. 내부 Harbor 주소로 `docker tag` 후 `docker push`함.
5. values 파일의 `<harbor>/<project>`를 실제 Harbor 주소로 치환함.
6. `helm upgrade --install`로 GPU Operator를 설치함.
7. `kubectl get pods -n gpu-operator`, `kubectl get nodes -o jsonpath=...`로 `nvidia.com/gpu` allocatable을 확인함.
8. vLLM Pod yaml에서 `resources.limits.nvidia.com/gpu: 1`로 GPU 스케줄링을 확인함.

## 내부 Harbor 적재 예시

```bash
export HARBOR_REGISTRY=harbor.internal:8443
export HARBOR_PROJECT=nvidia
export IMAGE_LIST=/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/images/operator_images_full_default_with_driver.txt

/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/scripts/03_load_tag_push_to_harbor.sh
```

## 설치 예시

```bash
export HARBOR_REGISTRY=harbor.internal:8443
export HARBOR_PROJECT=nvidia
export VALUES_TEMPLATE=/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/values/values-rocky98-host-driver-host-toolkit.yaml

/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/scripts/04_install_gpu_operator_host_driver.sh
```

## 검증 예시

```bash
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/scripts/05_verify_gpu_operator.sh
```

성공 기준:

```text
gpu-operator namespace의 Pod가 Running 또는 Completed
ClusterPolicy 상태가 ready
GPU 노드 Allocatable에 nvidia.com/gpu 값이 노출됨
vLLM Pod가 Pending이 아니라 Running으로 진입함
```

## 주의 지점

- GPU Operator는 Helm chart 형태로 설치됨. 단일 컨테이너 하나를 실행하는 개념이 아님.
- 드라이버를 Operator가 설치하려면 GPU worker node OS 버전이 맞아야 함.
- 폐쇄망에서 Operator-managed driver를 쓰면 Rocky 9.8 local package repo mirror가 필요함.
- host driver를 이미 설치하면 `driver.enabled=false`로 둘 수 있음.
- NFD가 이미 클러스터에 있으면 `nfd.enabled=false`로 바꿔야 중복 배포를 피함.
- Harbor가 사설 인증서를 쓰면 containerd/노드 신뢰 저장소와 imagePullSecret 구성이 필요함.
- 업무 이미지인 `rocky98-vllm`, `slm-smoke-test-api`와 GPU Operator 이미지는 별도 계층임.

## 공식 근거

- NVIDIA GPU Operator 현재 패치 버전은 `v26.3.3`로 문서화되어 있음.
- GPU Operator 기본 설치는 NVIDIA Driver, Container Toolkit, Device Plugin, DCGM Exporter, MIG Manager를 배포함.
- Driver container를 사용할 경우 GPU worker node OS 버전 정합성이 필요하고, host driver 선설치 시 OS 혼합 가능함.
- Air-gapped 설치는 chart fetch 후 내부 registry와 local package repository 구성을 요구함.

참조:

- https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/getting-started.html
- https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/install-gpu-operator-air-gapped.html
