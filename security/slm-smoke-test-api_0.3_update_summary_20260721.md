# SmokeTest API 0.3 반영 요약

- 갱신시각: 2026-07-21 13:27:15 KST +0900
- 교체 전: `slm-smoke-test-api_0.1-pip-removed.tar`
- 교체 후: `slm-smoke-test-api_0.3-vllm-dynamic-pip-removed.tar`
- 변경 핵심: 요청 바디 `vllm_base_url`을 통해 매번 다른 vLLM Service DNS/포트 호출 가능
- 추가 기능: `/capabilities`, `/vllm/completions`, `/vllm/embeddings`, `/vllm/multimodal/chat`, `/vllm/proxy`, `/smoke-run-full`
- 보안 상태: Rocky 9.8 기반, 실행 가능한 pip 제거, Trivy 취약점 0건
