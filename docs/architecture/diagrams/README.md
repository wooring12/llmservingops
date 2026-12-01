# 아키텍처 다이어그램 분류

## 현재 기준으로 먼저 볼 그림

| 파일 | 용도 |
|---|---|
| `HelpNow_KServe_LiteLLM_vLLM_Blue_Flow_20260804.png` | HelpNow → LiteLLM → KServe Predictor Service → vLLM의 온라인 요청과 fallback 주체 설명 |
| `llm서빙옵스-아키텍쳐.png` | 외부 진입, 모델별 LiteLLM Endpoint, KServe Control Plane, Predictor와 GPU까지 상세 객체 설명 |
| `llm서빙옵스-객체위주.png` | Service·Deployment·Pod·Container 관계 설명 |

## 검증 이력용 그림

| 파일 | 용도 |
|---|---|
| `KServe_LiteLLM_vLLM_Flow_20260804.png` | Smoke App을 호출자로 사용한 120B→20B fallback과 자동복구 실험 결과 |
| `User_L4_Envoy_Smoke_LiteLLM_KServe_vLLM_Flow_20260804.png` | 외부에서 Smoke App을 거쳐 전체 경로를 점검하는 통합 시험안 |

## 설계 대안·초기 제안 그림

`llm서빙옵스-아키텍쳐_KServe*`, `llm서빙옵스-아키텍쳐_공통DNS*`, `llm서빙옵스-아키텍쳐_단일*`, `llm서빙옵스-아키텍쳐_실제호출순서*`는 중앙 KServe Routing, 공통 DNS, 단일 LiteLLM Service 등을 비교한 초기 대안입니다. 이 그림에 표시된 KServe Gateway·InferenceGraph fallback은 현재 채택 구조가 아닙니다.

현재 원칙은 다음과 같습니다.

```text
온라인 추론: 외부 Client → LiteLLM → KServe Predictor Service → vLLM
내부 점검:   Smoke App → KServe Predictor Service → vLLM
fallback:    LiteLLM Router가 판단
상태 관리:   KServe Controller가 InferenceService를 reconcile
```
