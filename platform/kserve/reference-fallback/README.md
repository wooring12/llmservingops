# 120B→20B fallback 대상 모델

이 경로의 두 `InferenceService`는 LiteLLM fallback 실험을 재현하기 위한 기준 선언입니다.

- `gpt-oss-120b-isvc.yaml`: 주 모델
- `gpt-oss-20b-isvc.yaml`: fallback 모델
- `vllm-gpt-oss-120b-manual.yaml`: KServe 전환 전 수동 workload 참고본

2026-08-07 조회 기준 두 InferenceService는 실행 중이지 않습니다. YAML을 적용하는 것만으로 성공으로 판정하지 말고 Predictor `Ready`, EndpointSlice, `/v1/models`, 실제 Completion까지 검증해야 합니다.
