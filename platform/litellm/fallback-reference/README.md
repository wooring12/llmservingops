# LiteLLM 초기 환경 구성

> 이 문서는 최초 구성 시점의 기록이다. 현재 적용 경계는 상위 `README.md`와 `docs/current-state/`를 우선한다.

## 초기 범위

현재 Ready인 GPT-OSS 120B만 LiteLLM에 노출한다.

```text
HelpNow 또는 테스트 Client
→ litellm-proxy.slm-gateway.svc.cluster.local:4000
→ helpnow-reasoning-v1
→ hosted_vllm/openai/gpt-oss-120b
→ vllm-gpt-oss-120b-svc.slm-gpu.svc.cluster.local:8011/v1
```

20B와 Qwen Coder는 Ready Endpoint가 없으므로 초기 `config.yaml`에서 제외했다. 백엔드 준비 후 `model-catalog.yaml`의 제안값을 검토해 추가한다.

## 아직 필요한 작업

1. 고정한 LiteLLM 이미지를 Harbor에 저장
2. 실제 Secret을 파일로 남기지 않고 Kubernetes에 생성
3. `kubectl apply -k`로 LiteLLM 설치
4. 적용 후 `/health/liveliness`, `/v1/models`, 실제 Chat Completion 검증

실행 명령은 `LITELLM_INSTALL_COMMANDS.md`에 정리했다.

## Secret 주의

`secret.example.yaml`은 적용하지 않는다. 실값 파일은 `.gitignore`에 의해 제외되는 `secret.yaml` 또는 외부 Secret 관리 방식으로 생성한다.
