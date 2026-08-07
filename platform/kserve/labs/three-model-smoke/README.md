# KServe 3종 모델 Smoke 실험

## 구성

| 구분 | InferenceService | Model ID | Replica | Service DNS |
|---|---|---|---:|---|
| LLM | `smoke-llm` | `slm-smoke-llm` | 2 | `smoke-llm-predictor.slm-smoke-models.svc.cluster.local` |
| VLM | `smoke-vlm` | `slm-smoke-vlm` | 2 | `smoke-vlm-predictor.slm-smoke-models.svc.cluster.local` |
| Embedding | `smoke-embedding` | `slm-smoke-embedding` | 2 | `smoke-embedding-predictor.slm-smoke-models.svc.cluster.local` |

모델 서버는 Harbor의 다음 vLLM Digest를 공통으로 사용함.

```text
127.0.0.1:18091/slm/rocky98-vllm@sha256:f4339d80c9951b66c4e8372d23eef1688ad3d791ebb5fdc8acb89ee901df30ff
```

Smoke 앱은 별도 `slm-smoke-client` 네임스페이스에서 실행함.

## GPU 배치

MIG와 Time-slicing은 사용하지 않음. 같은 모델의 Replica 두 개가 동일한 GPU UUID를
보도록 `NVIDIA_VISIBLE_DEVICES`를 고정하고, Kubernetes의 `nvidia.com/gpu` Resource
요청은 사용하지 않음.

| 모델 | 물리 GPU | Replica별 메모리 제어 |
|---|---|---|
| LLM | GPU 1 | utilization 20%, KV Cache 1GiB 고정, 멀티모달 기능 비활성화 |
| VLM | GPU 2 | utilization 20%, KV Cache 1GiB 고정 |
| Embedding | GPU 3 | GPU memory utilization 10% |

같은 GPU의 다른 vLLM 프로세스 메모리가 utilization 자동 계산에 포함되므로 LLM과
VLM은 `--gpu-memory-utilization 0.20`과 `--kv-cache-memory-bytes 1073741824`를 함께
사용함. utilization은 시작 전 여유 메모리 검사에 사용하고 실제 KV Cache는 1GiB로 고정함.

GPU 0에서 실행 중인 호스트 Python 작업은 건드리지 않음. 이 구성은 Smoke 실험용이며,
Replica 두 개가 같은 물리 GPU를 공유하므로 GPU 장애에 대한 고가용성은 제공하지 않음.
또한 Kubernetes Scheduler가 GPU 점유를 추적하지 못하므로 운영 구성에는 사용하지 않음.

## 적용 순서

```bash
kubectl apply -f namespaces.yaml

kubectl -n slm-gpu get secret harbor-local -o json \
  | jq 'del(.metadata.namespace,.metadata.resourceVersion,.metadata.uid,.metadata.creationTimestamp,.metadata.managedFields) | .metadata.namespace="slm-smoke-models"' \
  | kubectl apply -f -

kubectl -n slm-gpu get secret harbor-local -o json \
  | jq 'del(.metadata.namespace,.metadata.resourceVersion,.metadata.uid,.metadata.creationTimestamp,.metadata.managedFields) | .metadata.namespace="slm-smoke-client"' \
  | kubectl apply -f -

kubectl apply -f models.yaml
kubectl apply -f smoke.yaml
```

Smoke 앱은 Harbor의 `0.1.1`을 Push한 뒤 다음 Digest로 고정함.

```text
127.0.0.1:18091/slm/cicd-lab-smoke-api@sha256:89d27dd365ff8d5843256ad3b44033e90bbac3e551a6649d4a73c0d5b88e42d6
```

VLM 기본 테스트 이미지는 Mermaid CLI 공식 저장소의 Flowchart SVG를 내려받아 변환한
600x700 PNG이며 Smoke 이미지 안에 포함함. 실행 시 외부 인터넷을 호출하지 않고 Base64
Data URL로 모델에 전달함.

## 호출 주소

Smoke Pod는 다음 값을 `/smoke-run-full` 요청 Body에 넣어 각 모델을 검사함.

```text
LLM:       http://smoke-llm-predictor.slm-smoke-models.svc.cluster.local/v1
VLM:       http://smoke-vlm-predictor.slm-smoke-models.svc.cluster.local/v1
Embedding: http://smoke-embedding-predictor.slm-smoke-models.svc.cluster.local/v1
```

## 2026-08-06 실측 검증 결과

- 세 InferenceService 모두 `Ready=True`, Deployment는 각각 `2/2 Ready`, Pod 재시작은 0회임.
- EndpointSlice는 모델별로 Ready Pod IP 두 개를 `8000/TCP` Endpoint로 등록함.
- 별도 네임스페이스의 Smoke Pod에서 세 Service의 `/v1/models`가 모두 HTTP 200과
  선언한 Model ID를 반환함.
- `/smoke-run-full` 결과는 LLM `성공 3 / 실패 0 / 지원 안 함 2`, VLM
  `성공 4 / 실패 0 / 지원 안 함 1`, Embedding `성공 2 / 실패 0 / 지원 안 함 3`임.
- 본래 기능 직접 호출은 LLM Chat HTTP 200, VLM 이미지 Chat HTTP 200, Embedding HTTP
  200 및 768차원 벡터 반환을 확인함.
- Mermaid Flowchart를 포함한 기본 VLM 전수 호출은 HTTP 200이며, 모델이 시작 단계
  `Christmas`와 최종 선택지 `Laptop`, `iPhone`, `Car`를 실제 응답에서 식별함.
- 검증 시점 GPU 메모리는 GPU 1 `40972 MiB`, GPU 2 `41328 MiB`, GPU 3
  `9172 MiB`였음. `gpu-memory-utilization`은 연산 사용률 제한이 아니라 vLLM 메모리
  설정이며 GPU 연산 시간은 Replica 간 경쟁할 수 있음.
