# KServe 구성

| 경로 | 의미 |
|---|---|
| `install/` | KServe 설치를 준비할 때 사용한 Profile과 값 |
| `labs/lifecycle-smoke/` | InferenceService 생성·복구 생명주기 검증 |
| `labs/three-model-smoke/` | LLM·VLM·Embedding 각 2 Replica와 별도 Smoke Namespace 실험 |
| `reference-fallback/` | LiteLLM 120B→20B fallback 대상의 재현용 InferenceService |

KServe는 기본 `InferenceService`만으로 다른 모델에 fallback하지 않습니다. fallback 정책은 `platform/litellm/`에서 관리하며, KServe는 선언된 Predictor의 생성과 상태 유지를 담당합니다.
