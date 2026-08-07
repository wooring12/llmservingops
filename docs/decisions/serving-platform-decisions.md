# 환경 구성 결정사항

## 확정

| 항목 | 결정 |
|---|---|
| LiteLLM 실행 형태 | Kubernetes Deployment·Service |
| LiteLLM namespace | `slm-gateway` |
| LiteLLM Service | `litellm-proxy:4000` |
| 초기 LiteLLM 백엔드 | 현재 Ready인 GPT-OSS 120B 하나 |
| LiteLLM vLLM Provider | `hosted_vllm` |
| KServe 초기 모드 | Standard Mode |
| KServe 파일럿 모델 | GPT-OSS 20B |
| 모델 workload namespace | 초기에는 기존 `slm-gpu` 유지 |
| 초기 모델 스토리지 | 단일 Node이므로 기존 HostPath 유지 후 PV/PVC 검토 |
| Secret 관리 | 예제만 저장하고 실값 파일은 제외 |
| LiteLLM 이미지 | `ghcr.io/berriai/litellm@sha256:af806882b7a6ced41658db5b6a7e98ed7b9b51d03b935e0417bf1c8552d688af` |
| Harbor 이미지 | `127.0.0.1:18091/slm/litellm@sha256:e8b253fda975eff5410776a02a4493827cbb63121be4b8343902a845120f29ef` |

## 확정 필요

| 항목 | 제안값 또는 선택지 |
|---|---|
| HelpNow 추론 모델 ID | `helpnow-reasoning-v1` |
| HelpNow 고속 모델 ID | `helpnow-fast-v1` |
| HelpNow 코딩 모델 ID | `helpnow-coding-v1` |
| LiteLLM 외부 접근 | NodePort, 기존 Reverse Proxy, Ingress/Gateway 중 선택 |
| PostgreSQL | 초기 파일럿 제외, Virtual Key·비용 관리 도입 시 추가 |
| KServe 네트워크 | Gateway API 또는 Ingress Controller |
| KServe 모델 저장소 | HostPath 유지 또는 신규 Retain PV/PVC |
| GPU 정책 | 기존 UUID 직접 지정 제거와 `nvidia.com/gpu` 요청 방식 전환 |

## 변경 금지 기준

HelpNow 모델 ID는 등록 후 수정할 수 없으므로 `proposed-not-registered` 상태가 `approved`로 바뀌기 전에는 HelpNow에 등록하지 않는다.
