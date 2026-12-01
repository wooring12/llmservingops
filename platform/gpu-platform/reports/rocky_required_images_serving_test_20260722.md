# Rocky 9.8 필수 이미지 전환 및 vLLM 서빙 테스트 결과

## 목적

폐쇄망 Kubernetes 환경에서 vLLM 서빙을 위해 필요한 GPU Operator 필수 부속 이미지까지 Rocky 9.8 기반으로 맞춘 뒤, 실제 GPU Pod에서 vLLM 서빙이 가능한지 검증함.

## 전제

- 테스트 서버 Host OS는 Ubuntu 20.04 계열임
- Host NVIDIA Driver는 이미 설치되어 있음
- Kubernetes는 k3s 기반임
- GPU는 `nvidia.com/gpu` 리소스로 4장 노출되어 있음
- 테스트 시점 Harbor는 Docker 기반 서비스 문제로 접근 불가 상태였음
- 따라서 이번 검증에서는 Harbor pull/push 대신 K3s containerd에 이미지 tar를 직접 import하여 기능 검증함
- 실제 폐쇄망 운영에서는 동일 tar를 Harbor에 적재한 뒤 YAML/Helm values의 image 주소를 Harbor 주소로 지정하면 됨

## Rocky 전환 완료 이미지

기존에 Rocky 기반이던 3개는 유지함.

| 구분 | 이미지 |
|---|---|
| vLLM 서버 | `rocky98-vllm:0.23.0-py31212-pip-removed` |
| SmokeTest API | `slm-smoke-test-api:0.3-vllm-dynamic-pip-removed` |
| GPU Operator 메인/Validator | `127.0.0.1:18091/slm/rocky98-gpu-operator:v26.3.3-repack` |

이번에 추가로 Rocky 9.8 기반 재패키징한 GPU Operator 필수 부속 이미지는 아래 4개임.

| 구분 | Rocky 전환 이미지 | tar 파일 | 크기 | SHA256 |
|---|---|---|---:|---|
| Container Toolkit | `127.0.0.1:18091/slm/rocky98-container-toolkit:v1.19.1-repack` | `rocky98-container-toolkit__v1.19.1-repack.tar` | 422M | `451732fe38b61b87478d63ab40f3c3c8400568f3aaf9b7b96efdbcd9344b523a` |
| Device Plugin / GFD | `127.0.0.1:18091/slm/rocky98-k8s-device-plugin:v0.19.3-repack` | `rocky98-k8s-device-plugin__v0.19.3-repack.tar` | 434M | `36d5227d1c5a0d1ded906776e53fb0d9a1a3a12d32f2fa9a829dbcff1505681c` |
| Node Feature Discovery | `127.0.0.1:18091/slm/rocky98-node-feature-discovery:v0.18.3-repack` | `rocky98-node-feature-discovery__v0.18.3-repack.tar` | 577M | `42a491ccc2b5a53871e8df1972287f122f9ec7544bb8c6ee2e18ce81a6e94f8f` |
| MIG Manager | `127.0.0.1:18091/slm/rocky98-k8s-mig-manager:v0.14.2-repack` | `rocky98-k8s-mig-manager__v0.14.2-repack.tar` | 374M | `ee04402f0610f5390bb8986479f9ed5d8cdaef95866d3b141bdd10460c149024` |

## 전환 방식

Docker daemon이 비정상 상태였으므로 `docker build` 방식은 사용하지 않음.

대신 기존 `rocky98-gpu-operator` 이미지의 Rocky 9.8 기반 레이어를 재사용하고, NVIDIA 공식 이미지에서 필요한 실행 파일과 설정 파일만 별도 레이어로 얹어 docker-save 형식 tar를 직접 생성함.

이 방식의 의미는 다음과 같음.

- 컨테이너 OS 기준은 Rocky Linux 9.8임
- NVIDIA 실행 바이너리 버전은 원본과 동일하게 유지함
- 원본 NVIDIA digest와는 달라지므로 SBOM/Trivy/기능 검증은 재수행 대상임
- NVIDIA 공식 이미지 자체가 아니라 로컬 재패키징 이미지임

생성 스크립트:

```text
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/required_components_rebase/manual_repack_required_rocky98_components.py
```

## K3s 반영 방식

Harbor가 접근 불가 상태였으므로, 테스트에서는 privileged helper Pod를 통해 K3s containerd에 이미지 tar를 직접 import함.

helper Pod:

```text
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/manifests/containerd-import-helper.yaml
```

적용 values:

```text
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/required_components_rebase/values-rocky98-all-required-template.yaml
```

Helm upgrade 결과:

```text
gpu-operator revision 6 deployed
```

## GPU Operator 전환 결과

DaemonSet 이미지가 모두 Rocky 재패키징 이미지로 변경됨.

```text
gpu-feature-discovery                        1/1  127.0.0.1:18091/slm/rocky98-k8s-device-plugin:v0.19.3-repack
gpu-operator-node-feature-discovery-worker   1/1  127.0.0.1:18091/slm/rocky98-node-feature-discovery:v0.18.3-repack
nvidia-container-toolkit-daemonset           1/1  127.0.0.1:18091/slm/rocky98-container-toolkit:v1.19.1-repack
nvidia-device-plugin-daemonset               1/1  127.0.0.1:18091/slm/rocky98-k8s-device-plugin:v0.19.3-repack
nvidia-mig-manager                           1/1  127.0.0.1:18091/slm/rocky98-k8s-mig-manager:v0.14.2-repack
nvidia-operator-validator                    1/1  127.0.0.1:18091/slm/rocky98-gpu-operator:v26.3.3-repack
```

노드 GPU 리소스도 유지됨.

```text
nvidia.com/gpu Capacity    4
nvidia.com/gpu Allocatable 4
```

Pod 내부 OS 확인 결과, 핵심 Pod 모두 `Rocky Linux 9.8 (Blue Onyx)`로 확인됨.

확인 대상:

- `vllm-kure-rocky-test`
- `nvidia-container-toolkit-daemonset`
- `nvidia-device-plugin-daemonset`
- `gpu-feature-discovery`
- `nvidia-mig-manager`
- `gpu-operator-node-feature-discovery-worker`

## vLLM 서빙 테스트

테스트 모델:

```text
nlpai-lab/KURE-v1
```

모델 hostPath:

```text
/srv/models/KURE-v1
```

vLLM 테스트 Pod/Service:

```text
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/manifests/vllm-kure-rocky-serving-test.yaml
```

Pod 상태:

```text
vllm-kure-rocky-test  1/1  Running
```

Pod 이벤트상 vLLM 이미지는 외부 pull 없이 노드 로컬 이미지로 접근됨.

```text
Container image "rocky98-vllm:0.23.0-py31212-pip-removed" already present on machine and can be accessed by the pod
```

Pod 내부 GPU 확인:

```text
0, NVIDIA A100 80GB PCIe, 2454 MiB, 81920 MiB
```

Service DNS 호출:

```text
http://vllm-kure-rocky-test-svc.slm-gpu.svc.cluster.local:8012/v1/models
http://vllm-kure-rocky-test-svc.slm-gpu.svc.cluster.local:8012/v1/embeddings
```

`/v1/models` 응답:

```json
{
  "id": "nlpai-lab/KURE-v1",
  "root": "/models/KURE-v1",
  "max_model_len": 8192
}
```

`/v1/embeddings` 응답 요약:

```json
{
  "model": "nlpai-lab/KURE-v1",
  "embedding_dimension": 1024,
  "usage": {
    "prompt_tokens": 15,
    "total_tokens": 15,
    "completion_tokens": 0
  }
}
```

host port-forward 기반 curl 테스트도 성공함.

```text
127.0.0.1:18012 -> vllm-kure-rocky-test-svc:8012 -> Pod:8000
```

## 증적 파일

```text
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/gpu_operator_pods_after_rocky_repack.txt
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/gpu_operator_pod_images_after_rocky_repack.txt
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/gpu_operator_daemonset_images_after_rocky_repack.txt
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/node_gpu_capacity_allocatable_after_rocky_repack.txt
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/pod_os_release_after_rocky_repack.txt
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/vllm_kure_models_service_dns.json
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/vllm_kure_embedding_service_dns_summary.json
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/vllm_kure_models_portforward.json
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/vllm_kure_embedding_portforward_summary.json
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/vllm_kure_nvidia_smi.csv
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/vllm_kure_rocky_test_log_tail.txt
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/clusterpolicy_after_rocky_required_images.yaml
/srv/airgap/slm_gpu_operator_rocky98_airgap_20260721/reports/serving_test_20260722/helm_values_after_rocky_required_images.yaml
```

## 결론

vLLM 서빙에 필요한 GPU Operator 필수 부속 이미지까지 Rocky 9.8 기반으로 전환한 뒤, Kubernetes에서 GPU 리소스 노출과 vLLM GPU 서빙을 확인함.

이번 검증 기준으로는 아래 조건을 모두 만족함.

- GPU Operator 메인 이미지 Rocky 기반
- Container Toolkit Rocky 기반
- Device Plugin/GFD Rocky 기반
- Node Feature Discovery Rocky 기반
- MIG Manager Rocky 기반
- vLLM 서버 이미지 Rocky 기반
- vLLM Pod 내부 GPU 인식 성공
- KURE-v1 embedding API 응답 성공
- Service DNS 및 port-forward 경유 API 호출 성공

따라서 현재 범위에서는 Rocky 기반 필수 이미지 세트로 Kubernetes vLLM 서빙 가능하다고 판단함.

단, 실제 폐쇄망 운영 반입 시에는 이번 테스트처럼 containerd 직접 import가 아니라 Harbor 적재 방식으로 진행해야 함. 또한 새로 재패키징된 4개 이미지에 대한 Trivy/SBOM/보안 소명은 별도 산출물로 갱신 필요함.
