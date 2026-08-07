# GPU Operator 설치/검증 결과

## 결론

- Helm release `gpu-operator` 설치 완료
- ClusterPolicy 상태 `ready`
- Kubernetes node GPU 리소스 등록 완료
- `nvidia.com/gpu` Capacity `4`, Allocatable `4`
- Host NVIDIA Driver는 기존 설치본 사용
- NVIDIA Container Toolkit은 Operator 제공 `v1.19.1` 적용
- GPU Operator 이미지는 Rocky Linux 9.8 기반 재패키징 이미지 사용
- GPU 요청 Pod 내부 `nvidia-smi` 실행 성공

## 적용 구성

| 항목 | 값 |
|---|---|
| Namespace | `gpu-operator` |
| Helm chart | `charts/gpu-operator-v26.3.3.tgz` |
| Values | `values/rendered-values-host-driver-host-toolkit.yaml` |
| Operator image | `127.0.0.1:18091/slm/rocky98-gpu-operator:v26.3.3-repack` |
| Device Plugin image | `127.0.0.1:18091/slm/k8s-device-plugin:v0.19.3` |
| NFD image | `127.0.0.1:18091/slm/node-feature-discovery:v0.18.3` |
| MIG Manager image | `127.0.0.1:18091/slm/k8s-mig-manager:v0.14.2` |
| Container Toolkit | `127.0.0.1:18091/slm/container-toolkit:v1.19.1` |
| DCGM Exporter | 비활성화 |

## 조치 내역

1. Host `nvidia-smi` 확인
   - A100 80GB 4장 인식 확인
   - Host Driver `535.171.04`
   - CUDA Driver API 표시 `12.2`

2. Helm 준비
   - `/data4/bin/helm` 경로에 사용자 실행용 Helm `v3.18.4` 배치

3. Harbor pull secret 생성
   - `gpu-operator` namespace에 `harbor-local` secret 생성

4. GPU Operator values 조정
   - driver는 host 설치 전제로 비활성화
   - toolkit은 host 설치본 `1.13.5`가 GPU Operator v26.3.3와 맞지 않아 Operator 제공 `1.19.1` 활성화
   - device-plugin/NFD/GFD/MIG manager 활성화
   - Harbor imagePullSecrets 반영
   - Operator/Validator imagePullPolicy는 최종적으로 `IfNotPresent`로 설정

5. Rocky 9.8 Operator 이미지 수정
   - 최초 재패키징 이미지에 `/opt/validator/manifests` 누락 확인
   - 원본 NVIDIA GPU Operator 이미지에서 `/opt/validator` 추출
   - Dockerfile에 `/opt/validator` COPY 추가
   - 이미지 재빌드 및 Harbor 재푸시

6. Toolkit 활성화
   - 최초 GPU 요청 Pod 실행 시 runtime hook 오류 발생
   - 오류: `No help topic for 'enable-cuda-compat'`
   - host `nvidia-ctk` 버전 `1.13.5`가 해당 hook을 지원하지 않음
   - Operator의 `container-toolkit:v1.19.1`을 활성화하여 K3s/containerd NVIDIA runtime 구성 보정

7. DCGM Exporter 비활성화
   - DCGM exporter가 GPU profiling module 오류로 CrashLoop 발생
   - vLLM 구동과 GPU resource allocation 필수 컴포넌트가 아니므로 비활성화
   - 비활성화 후 ClusterPolicy `ready` 확인

8. GPU 할당 스모크 테스트
   - `nvidia.com/gpu: 1` 요청 Pod 생성
   - `runtimeClassName: nvidia` 적용
   - 컨테이너 내부 `nvidia-smi` 실행 성공
   - Pod 상태 `Completed`, exitCode `0`

## 우여곡절 히스토리

### 1. 출발점

처음 목표는 폐쇄망 Kubernetes 환경에서 vLLM Pod가 GPU를 정상적으로 물 수 있는지 확인하는 것이었음.
단순히 host OS에서 `nvidia-smi`가 되는지만으로는 부족함. Kubernetes가 GPU를 스케줄링 자원으로 인식해야 하고, 실제 Pod 내부에서도 GPU 장치와 NVIDIA 라이브러리를 사용할 수 있어야 함.

따라서 검증 기준을 세 단계로 잡음.

1. Host OS에서 GPU 인식
2. Kubernetes node의 `nvidia.com/gpu` Capacity/Allocatable 노출
3. GPU를 요청한 Pod 내부에서 `nvidia-smi` 실행 성공

### 2. Host GPU 확인

먼저 host OS에서 `nvidia-smi`를 실행함.
A100 80GB 4장이 정상적으로 보였고, Driver `535.171.04`, CUDA Driver API `12.2`로 확인됨.

이 결과로 “물리 GPU와 host driver는 살아 있음”을 확인함.
다만 이 상태만으로는 Kubernetes에서 GPU Pod를 띄울 수 있다는 뜻은 아님. Kubernetes는 host의 GPU를 자동으로 알지 못하고, Device Plugin이나 GPU Operator가 `nvidia.com/gpu` 리소스를 kubelet에 등록해야 함.

### 3. 초기 Kubernetes 상태 확인

`kubectl describe node`로 확인했을 때 처음에는 `nvidia.com/gpu`가 0으로 보였음.
이는 GPU가 없는 것이 아니라 Kubernetes에 GPU resource exporter 역할을 하는 구성요소가 빠졌다는 의미였음.

이 때문에 GPU Operator 설치가 필요하다고 판단함.
단, 이번 환경은 폐쇄망 반입을 전제로 하므로 외부 registry에서 직접 pull하는 방식이 아니라 내부 Harbor에 이미지를 올리고, Helm chart와 values로 설치하는 방식으로 진행함.

### 4. Helm 부재 문제

서버에 `helm` 명령이 없었음.
시스템 패키지로 설치하려면 root 권한이 필요할 수 있으므로 `/data4/bin/helm`에 사용자 실행용 Helm 바이너리를 배치함.

이 조치는 host OS 전역 설치가 아니라 작업 디렉토리 내 실행 파일 사용임.
폐쇄망에서도 같은 방식으로 Helm 바이너리를 반입해 특정 경로에서 실행 가능함.

### 5. Harbor Secret과 Values 구성

Operator 이미지는 내부 Harbor 주소를 기준으로 참조해야 했음.
그래서 `gpu-operator` namespace를 만들고 `harbor-local` imagePullSecret을 생성함.

이후 values 파일을 구성함.
처음 판단은 “host에 NVIDIA Driver와 Container Toolkit이 이미 있으니 driver/toolkit은 끄고 device-plugin만 올리자”였음.

그 이유는 실제 폐쇄망 GPU 서버에서 드라이버는 host OS에 이미 설치되어 있을 가능성이 높고, vLLM 구동 목적에서는 driver를 Pod가 설치하는 것보다 host 표준 설치본을 쓰는 편이 운영 리스크가 낮기 때문임.

### 6. 첫 Helm 설치 실패

첫 설치는 values 형식 문제로 실패함.
GPU Operator chart 안에는 두 종류의 imagePullSecrets 형식이 섞여 있었음.

- Operator Deployment/NFD PodSpec 쪽은 Kubernetes 표준 형식인 `{name: harbor-local}` 필요
- NVIDIA `ClusterPolicy` CRD 내부는 문자열 리스트인 `harbor-local` 필요

처음에는 이를 하나의 형식으로 통일해서 넣었고, 그 결과 `ClusterPolicy` validation 오류와 Helm patch 오류가 발생함.
이후 값을 분리해서 수정함.

이 과정에서 failed release가 Helm history에 남아 patch 계산이 꼬였기 때문에, 기존 `gpu-operator` release를 제거하고 정상 values로 fresh install함.

### 7. GPU 노드 미인식 문제

Helm release는 설치됐지만 초기에 Operator 로그에는 `No GPU node can be found in the cluster`가 보였음.
NFD가 NVIDIA PCI 장치를 감지하기 전이거나, node label 반영이 늦은 상태였음.

조금 뒤 node label에 `feature.node.kubernetes.io/pci-10de.present=true`와 `nvidia.com/gpu.present=true`가 반영되면서 Operator가 GPU 노드를 인식함.
그 후 Device Plugin, GFD, MIG manager, validator가 생성됨.

이 시점에서 `nvidia.com/gpu` Capacity/Allocatable이 `4`로 올라와 Kubernetes 리소스 등록은 성공함.

### 8. Validator 이미지 누락 문제

다음 문제는 `nvidia-operator-validator`였음.
Pod가 실행되다가 아래 오류로 실패함.

```text
panic: open /opt/validator/manifests/cuda-workload-validation.yaml: no such file or directory
```

원인은 직접 만든 Rocky 9.8 기반 GPU Operator 재패키징 이미지에 `/opt/validator/manifests`가 빠져 있었기 때문임.
즉, `gpu-operator`, `manage-crds`, `nvidia-validator` 바이너리는 복사했지만, validator가 내부에서 참조하는 workload manifest 파일을 누락한 상태였음.

원본 NVIDIA GPU Operator 이미지에는 `/opt/validator/manifests/cuda-workload-validation.yaml`, `/opt/validator/manifests/plugin-workload-validation.yaml`가 존재함을 확인함.
이 경로를 추출해 Rocky 9.8 재패키징 Dockerfile에 추가하고 이미지를 다시 빌드/푸시함.

이후 validator는 정상화됨.

### 9. DCGM Exporter CrashLoop 문제

DCGM exporter는 GPU metric 수집용 컴포넌트임.
실행 중 DCGM profiling module 오류가 발생해 CrashLoop가 발생함.

```text
DCGM collector for entity type 'GPU' cannot be initialized
```

이 컴포넌트는 vLLM Pod가 GPU를 사용하는 데 필수는 아님.
목표가 “GPU 서빙 가능 여부 검증”이므로, 모니터링용 DCGM exporter 때문에 전체 ClusterPolicy가 notReady로 보이는 것은 이번 목적에 맞지 않다고 판단함.

따라서 DCGM exporter는 비활성화함.
이후 ClusterPolicy는 `ready` 상태가 됨.

### 10. 실제 GPU Pod 실행 실패

`nvidia.com/gpu: 1`을 요청하는 스모크 Pod를 실행했을 때 처음에는 실패함.
오류는 아래와 같았음.

```text
No help topic for 'enable-cuda-compat'
```

이 오류는 GPU 자체 문제가 아니라 NVIDIA Container Toolkit 버전 정합성 문제였음.
host에 설치된 `nvidia-ctk`는 `1.13.5`였고, GPU Operator v26.3.3 계열이 기대하는 hook 옵션과 맞지 않았음.

처음에는 host toolkit을 그대로 쓰려고 했지만, 실제 GPU Pod 실행까지 검증하려면 Toolkit도 Operator가 제공하는 최신 구성으로 맞춰야 한다고 판단함.

### 11. Container Toolkit 활성화

values에서 `toolkit.enabled=true`로 변경하고, 내부 Harbor의 `container-toolkit:v1.19.1` 이미지를 사용하도록 설정함.
이후 Toolkit DaemonSet이 올라오면서 K3s/containerd의 NVIDIA runtime 구성이 보정됨.

그 과정에서 Device Plugin이 롤링 재시작되며 일시적으로 `Allocatable=0`으로 내려갔음.
이는 장애라기보다 Device Plugin 재등록 중 발생한 과도 상태임.

Device Plugin rollout 완료 후 다시 `capacity=4`, `allocatable=4`로 회복됨.

### 12. Harbor/Docker 이슈

Toolkit 활성화 이후 이 테스트 서버의 Docker service가 inactive 상태가 됨.
이 서버의 Harbor는 Docker compose 기반으로 떠 있었기 때문에, Docker가 내려가자 Harbor 18091도 응답하지 않게 됨.

다만 K3s는 Docker가 아니라 자체 containerd를 사용함.
따라서 Kubernetes GPU Pod 실행과 Docker 기반 Harbor 실행은 분리해서 봐야 함.

실제 폐쇄망 구성에서 Harbor가 별도 registry 서버에 있다면 이 문제는 vLLM Pod 실행 경로와 직접 연결되지 않음.
이번 테스트 서버에서는 local Harbor도 같은 장비의 Docker 위에 있었기 때문에 부수적으로 드러난 이슈임.

현재 사용자 권한으로는 `systemctl start docker`가 interactive authentication에 막혀 Docker/Harbor를 복구하지 못함.
하지만 K3s/containerd에는 필요한 이미지가 이미 캐시되어 있었기 때문에 `imagePullPolicy: IfNotPresent`로 GPU 스모크 Pod를 재실행해 검증을 완료함.

### 13. 최종 성공 기준 달성

최종적으로 아래 두 가지가 모두 확인됨.

```text
a101-ws-c621e-sage-series capacity=4 allocatable=4
```

```text
GPU 요청 Pod 내부 nvidia-smi 실행 성공
```

따라서 이번 검증의 결론은 “Kubernetes에서 GPU 리소스를 노출하고, 실제 Pod 내부에서 GPU를 사용할 수 있는 상태까지 도달함”임.
vLLM Pod 배포를 위한 핵심 기반은 충족됨.

## 최종 검증 결과

```text
a101-ws-c621e-sage-series capacity=4 allocatable=4
```

```text
ClusterPolicy state: ready
Ready condition: True
Error condition: False
```

## 산출물

| 파일 | 용도 |
|---|---|
| `values/rendered-values-host-driver-host-toolkit.yaml` | 실제 설치에 사용한 Helm values |
| `images/tars/rocky98-gpu-operator__v26.3.3-repack.tar` | 수정된 Rocky 9.8 GPU Operator 반입 이미지 |
| `images/tars/rocky98-gpu-operator__v26.3.3-repack.tar.sha256` | 이미지 tar 무결성 검증 |
| `reports/k8s/gpu_operator_pods_after_install.txt` | 설치 후 Pod 증적 |
| `reports/k8s/gpu_operator_daemonsets_after_install.txt` | 설치 후 DaemonSet 증적 |
| `reports/k8s/clusterpolicy_after_install.yaml` | ClusterPolicy 최종 상태 |
| `reports/k8s/node_describe_after_gpu_operator.txt` | Node GPU capacity/allocatable 증적 |
| `reports/k8s/gpu_operator_pods_final.txt` | 최종 Pod 상태 |
| `reports/k8s/gpu_operator_daemonsets_final.txt` | 최종 DaemonSet 상태 |
| `reports/k8s/gpu_allocatable_final.txt` | 최종 GPU capacity/allocatable |
| `reports/k8s/gpu_alloc_smoke_nvidia_smi.log` | GPU 요청 Pod 내부 nvidia-smi 결과 |
| `reports/trivy/rocky98-gpu-operator_v26.3.3-repack.trivy.json` | Trivy 취약점 JSON |
| `reports/trivy/rocky98-gpu-operator_v26.3.3-repack.trivy.txt` | Trivy 취약점 TXT |
| `reports/trivy/rocky98-gpu-operator_v26.3.3-repack.trivy_summary.json` | Trivy 취약점 요약 |
| `reports/sbom/rocky98-gpu-operator_v26.3.3-repack.cdx.json` | CycloneDX SBOM |

## Trivy 요약

| Severity | Count |
|---|---:|
| Critical | 0 |
| High | 3 |
| Medium | 6 |
| Low | 0 |
| Unknown | 4 |

## 운영 판단

- vLLM Pod 스케줄링 관점의 필수 성공 조건은 `nvidia.com/gpu` Allocatable 노출임
- 현재 해당 조건은 충족됨
- 실제 GPU 요청 Pod 내부 `nvidia-smi`도 성공했으므로 GPU runtime 경로까지 검증됨
- DCGM exporter는 모니터링용 부가 컴포넌트임
- 폐쇄망 본환경에서 DCGM 메트릭까지 요구되면 별도 호환 조합 확인 필요
- 본 구동 목적이 vLLM GPU 서빙이면 Device Plugin, RuntimeClass, hostPath 모델 마운트, Harbor image pull 검증이 우선임

## 남은 주의사항

- 이 테스트 서버의 Harbor는 Docker 기반으로 실행 중이었음
- Toolkit 활성화 이후 system Docker service가 inactive 상태로 내려감
- 현재 사용자 권한으로 `systemctl start docker` 실행 시 interactive authentication이 필요해 복구하지 못함
- K3s/containerd 기반 GPU Pod 실행은 성공함
- 폐쇄망 본환경처럼 Harbor가 별도 registry 서버에 있으면 이 이슈는 vLLM Pod 실행 경로와 분리됨
