# LLM ServingOps 아키텍처

## 1. 실제 추론 요청 경로

```text
외부 Client
  → L4 / Ingress / Gateway
  → LiteLLM Service:4000
  → LiteLLM Pod
  → KServe가 생성한 Predictor Service:80
  → Ready vLLM Predictor Pod:8000
  → GPU와 모델 가중치
  → 같은 경로로 응답 반환
```

- LiteLLM은 외부에 노출할 논리 Model ID를 실제 vLLM Model ID와 Service DNS로 변환하고, 정책에 따라 fallback을 수행합니다.
- KServe Controller는 요청 경로 바깥에서 `InferenceService`를 Deployment·Service·Pod로 변환하고 상태를 유지합니다.
- Predictor Service는 요청 Body를 해석하지 않고, Selector와 EndpointSlice를 근거로 Ready Pod에 네트워크 연결을 전달합니다.
- vLLM Pod가 `/v1/models`, `/v1/chat/completions`, `/v1/embeddings` 같은 HTTP API를 실제로 처리합니다.

## 2. 배포·운영 제어 경로

```text
개발자 변경
  → Git 저장소
  → Jenkins 테스트·이미지 빌드
  → Harbor 이미지 Push와 Digest 확정
  → GitOps Manifest의 Digest 변경
  → Argo CD Sync
  → InferenceService 갱신
  → KServe Reconcile
  → Predictor Deployment·Service·Pod 갱신
```

Harbor는 온라인 추론 요청의 중간 경로가 아닙니다. Pod를 만들 때 Kubernetes 런타임이 이미지를 Pull하는 저장소입니다.

## 3. 내부 Smoke Test 경로

```text
운영자
  → Smoke Service의 POST /smoke-run-full
  → Smoke Pod
  → 요청 Body의 vllm_base_url
  → KServe Predictor Service
  → vLLM Pod의 모델별 API
  → Smoke Pod가 결과를 성공·실패·지원 안 함으로 정리
  → 운영자에게 JSON 반환
```

Smoke App은 별도 네임스페이스에서 KServe 모델 Service를 직접 검사합니다. LiteLLM 자체의 fallback 정책을 검사할 때만 `vllm_base_url` 대신 LiteLLM 공개 API 계약에 맞춘 별도 시나리오가 필요합니다.

## 4. 선언과 실행 주체

| 원하는 동작 | 근거가 되는 선언 | 실행·관리 주체 |
|---|---|---|
| 논리 모델 라우팅·fallback | LiteLLM `config.yaml`의 `model_list`, `router_settings.fallbacks` | LiteLLM Pod |
| 모델 Pod와 Service 생성 | KServe `InferenceService` | KServe Controller와 Kubernetes Controller |
| Service에서 Pod 선택 | Service Selector, Pod Label, Ready EndpointSlice | Kubernetes 네트워크 계층 |
| 실제 추론 | vLLM 실행 인자, `--served-model-name`, API 요청 Body | vLLM Predictor Pod |
| 종합 기능 점검 | Smoke App 코드와 `/smoke-run-full` 요청 Body | Smoke Pod |

## 5. 대표 자료

- [최종 온라인 ServingOps 흐름](diagrams/HelpNow_KServe_LiteLLM_vLLM_Blue_Flow_20260804.png)
- [상세 구성요소 아키텍처](diagrams/llm서빙옵스-아키텍쳐.png)
- [2026-08-04 fallback 실험 구조](diagrams/KServe_LiteLLM_vLLM_Flow_20260804.png)
- [구성요소 객체 위주](diagrams/llm서빙옵스-객체위주.png)
- [상세 용어·운영 설명](serving-ops-report.md)
- [전체 다이어그램 분류표](diagrams/README.md)

그림은 설명 관점에 따라 생략되는 구성요소가 다르므로, 실제 적용 여부는 항상 `docs/current-state/`와 Kubernetes 조회 결과를 기준으로 판단합니다.
