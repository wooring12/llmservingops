# LiteLLM 구성

`fallback-reference/`는 외부 요청에 고정 논리 Model ID를 제공하고 KServe의 두 Predictor 사이에서 fallback을 수행한 기준 구성입니다.

```text
helpnow-reasoning-v1
  → 120B Predictor
  → 실패 조건 충족 시 helpnow-reasoning-fallback
  → 20B Predictor
```

fallback의 실행 주체는 KServe가 아니라 LiteLLM Router입니다. KServe는 각 모델의 Predictor workload와 Service를 관리합니다.

2026-08-07 현재 LiteLLM Deployment는 Ready지만 두 대상 InferenceService가 없으므로 이 체인은 현재 활성 서비스로 보지 않습니다. 재적용 전 `config.yaml`의 DNS, Model ID, timeout, retry 정책을 실제 대상에 맞추고 Secret을 외부에서 생성해야 합니다.
