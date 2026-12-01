# LiteLLM 설치 결과

- 검증일: 2026-08-04
- Namespace: `slm-gateway`
- Deployment: `litellm-proxy`
- Service: `litellm-proxy:4000` (`ClusterIP`)
- 클러스터 외부 공개: 미구성

## 이미지

| 구분 | 값 |
|---|---|
| 공식 원본 | `ghcr.io/berriai/litellm@sha256:af806882b7a6ced41658db5b6a7e98ed7b9b51d03b935e0417bf1c8552d688af` |
| 내부 Harbor | `127.0.0.1:18091/slm/litellm@sha256:e8b253fda975eff5410776a02a4493827cbb63121be4b8343902a845120f29ef` |
| 로컬 Image ID | `sha256:3774a774af9527ea84069092830d1e12e3499a817e734d7ff4557292e624e4e7` |

Deployment는 변경 가능한 태그가 아니라 내부 Harbor digest를 참조한다.

## 설치 결과

```text
Pod: litellm-proxy-cbbbb6464-qvlzp
Ready: 1/1
Status: Running
Restart: 0
Pod IP: 192.0.2.165
Service ClusterIP: 198.51.100.210
EndpointSlice: 192.0.2.165:4000
```

Pod IP와 ClusterIP는 재생성 시 바뀔 수 있으므로 운영 연결에서는 DNS 이름 `litellm-proxy.slm-gateway.svc.cluster.local:4000`을 사용한다.

## 라우팅

```text
helpnow-reasoning-v1
→ hosted_vllm/openai/gpt-oss-120b
→ vllm-gpt-oss-120b-svc.slm-gpu.svc.cluster.local:8011/v1
→ GPT-OSS 120B
```

## 검증 결과

| 검증 | 결과 |
|---|---|
| Deployment rollout | 성공 |
| `/health/liveliness` | `"I'm alive!"` |
| 인증된 `/v1/models` | `helpnow-reasoning-v1` 반환 |
| `/v1/chat/completions` | 성공 |
| 실제 답변 | `연결이 정상적으로 작동하고 있습니다.` |
| 백엔드 fingerprint | `vllm-0.23.0-bc897fa0` |

첫 Chat Completion은 `max_tokens=64`가 reasoning에 모두 사용돼 `finish_reason=length`, `content=null`이었다. `reasoning_effort=low`, `max_tokens=256`으로 재검증해 `finish_reason=stop`과 최종 content를 확인했다.

## 해결한 설치 장애

초기 Pod는 비공개 Harbor 인증이 없어 `ImagePullBackOff`였다.

```text
authorization failed: no basic auth credentials
```

`slm-gateway` Namespace에 `kubernetes.io/dockerconfigjson` 타입의 `harbor-registry` Secret을 만들고 Deployment의 `imagePullSecrets`에서 참조해 해결했다.

## 남은 작업

1. HelpNow에서 접근할 네트워크 방식 결정
2. 수정할 수 없는 HelpNow 모델 ID 최종 승인
3. 비용 추적이 필요하면 LiteLLM model cost 정보 설정
4. PostgreSQL 기반 Virtual Key·사용량 관리 필요 여부 결정
5. KServe 설치 및 20B 파일럿은 별도 단계로 진행

현재 LiteLLM 로그의 cost map 경고는 호출 실패가 아니며, 비용 필드를 설정하기 전까지 비용이 0으로 집계될 수 있다는 의미다.
