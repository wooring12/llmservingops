# KServe 환경 구성

> 이 문서는 최초 설치 준비 시점의 제약을 기록한 이력이다. 현재 클러스터에는 KServe가 설치되어 있으므로 실행 상태는 `docs/current-state/`를 우선한다.

## 선택한 방향

초기 도입은 KServe 0.18 Standard Mode와 일반 `InferenceService`를 사용한다. `LLMInferenceService`, Knative, Istio, KEDA, Envoy AI Gateway 및 LWS는 초기 범위에서 제외한다.

## 설치 전 차단 항목

```text
Helm 없음
yq 없음
cert-manager 없음
Gateway API와 Ingress Controller 모두 없음
KServe 이미지 미확보
기존 120B GPU 사용이 Kubernetes resources에 기록되지 않음
```

## 파일럿 원칙

1. 기존 120B Service는 유지한다.
2. 20B 모델 하나로 별도 InferenceService를 시험한다.
3. 실제 모델 가중치, GPU 할당, Readiness, Endpoint 및 API 응답을 모두 검증한다.
4. KServe가 생성한 하위 Deployment·Service를 직접 수정하지 않는다.
5. 변경은 InferenceService 또는 ServingRuntime 원본 YAML에서 수행한다.

## 아직 설치하지 않는 이유

현재 환경에는 KServe Standard Mode 필수 의존성과 네트워크 Controller가 없다. 또한 Kubernetes가 기존 GPU 0 사용을 resource allocation으로 보지 못하므로 신규 GPU Pod 배포 전에 충돌 방지책이 필요하다.
