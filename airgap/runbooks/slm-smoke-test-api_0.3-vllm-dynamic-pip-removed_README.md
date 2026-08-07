# SLM Smoke Test API vLLM Full

폐쇄망 DEV 노드에서 GPU 노드의 vLLM OpenAI-compatible API를 검증하기 위한 FastAPI 컨테이너임.

## 역할

| SmokeTest API | 내부 호출 대상 | 용도 |
|---|---|---|
| `GET /health` | 없음 | SmokeTest API 자체 상태 확인 |
| `GET /capabilities` | 없음 | 구현된 테스트 기능 목록 확인 |
| `GET /vllm/models?vllm_base_url=...` | `GET /v1/models` | vLLM 모델 등록 확인 |
| `POST /test-chat` | `POST /v1/chat/completions` | 단일 프롬프트 채팅 테스트 |
| `POST /chat` | `POST /v1/chat/completions` | 멀티턴 messages 테스트 |
| `POST /vllm/chat/completions` | `POST /v1/chat/completions` | OpenAI chat 형태 직접 테스트 |
| `POST /vllm/completions` | `POST /v1/completions` | completion 계열 테스트 |
| `POST /vllm/embeddings` | `POST /v1/embeddings` | 임베딩 모델 테스트 |
| `POST /vllm/multimodal/chat` | `POST /v1/chat/completions` | 이미지 URL/base64 포함 VLM 테스트 |
| `POST /vllm/proxy` | 요청값에 따름 | vLLM 임의 endpoint 수동 테스트 |
| `POST /smoke-run` | models + chat | 기존 호환용 스모크런 |
| `POST /smoke-run-full` | 선택 기능 묶음 | 모델 타입별 전체 테스트 |
| `GET /results` | 없음 | 저장된 결과 JSON 목록 |

## 이미지 빌드

```bash
cd /data4/work/slm/serving/slm-smoke-test-api-vllm-full
docker build -t slm-smoke-test-api:0.3-vllm-dynamic-pip-removed .
```

무엇을 함: Rocky 9.8 기반 SmokeTest API 이미지를 빌드함.

## Docker 실행 예시

```bash
docker run -d \
  --name slm-smoke-test-api \
  -p 8080:8080 \
  -e VLLM_BASE_URL=http://<GPU_OR_VLLM_SERVICE>:8011/v1 \
  -e VLLM_MODEL=openai/gpt-oss-120b \
  -e RESULT_DIR=/app/results \
  -v /data/slm-smoke-results:/app/results \
  slm-smoke-test-api:0.3-vllm-dynamic-pip-removed
```

무엇을 함: SmokeTest API가 GPU 서버 vLLM 주소를 바라보도록 실행함.

`VLLM_BASE_URL`은 기본값임. 요청 바디에 `vllm_base_url`을 넣으면 그 요청은 바디에 적힌 Service DNS/포트로 호출함.

## Kubernetes exec 방식

SmokeTest Pod 안에서 호출할 때는 아래처럼 매번 타깃 vLLM Service DNS를 바꿔 넣으면 됨.

```bash
kubectl exec -n slm-dev smoke-gpt -- \
  curl -s http://127.0.0.1:8080/smoke-run-full \
    -H "Content-Type: application/json" \
    -d '{
      "vllm_base_url": "http://vllm-gpt-oss-120b-svc.slm-gpu.svc.cluster.local:8011/v1",
      "model": "openai/gpt-oss-120b",
      "features": ["models", "chat"],
      "chat_prompt": "정상 동작 여부를 한 문장으로 답하라.",
      "max_tokens": 64,
      "temperature": 0
    }' | jq
```

무엇을 함: `smoke-gpt` Pod 내부에서 SmokeTest API를 호출하고, SmokeTest API가 지정된 GPT vLLM Service DNS로 다시 호출함.

```bash
kubectl exec -n slm-dev smoke-gpt -- \
  curl -s http://127.0.0.1:8080/smoke-run-full \
    -H "Content-Type: application/json" \
    -d '{
      "vllm_base_url": "http://vllm-kure-v1-svc.slm-gpu.svc.cluster.local:8012/v1",
      "model": "nlpai-lab/KURE-v1",
      "features": ["models", "embeddings"],
      "embedding_input": "폐쇄망 SLM 서빙환경 스모크 테스트"
    }' | jq
```

무엇을 함: 같은 SmokeTest Pod에서 KURE vLLM Service DNS/포트만 바꿔 임베딩 테스트를 수행함.

```bash
kubectl exec -n slm-dev smoke-gpt -- \
  curl -s 'http://127.0.0.1:8080/vllm/models?vllm_base_url=http://vllm-kf-deberta-svc.slm-gpu.svc.cluster.local:8013/v1' | jq
```

무엇을 함: GET 요청에서는 쿼리스트링으로 `vllm_base_url`을 넘겨 특정 vLLM Service의 모델 등록 상태를 확인함.

## 공통 확인

```bash
curl -s http://localhost:8080/health | jq
curl -s http://localhost:8080/capabilities | jq
curl -s http://localhost:8080/vllm/models | jq
```

무엇을 함: SmokeTest API 상태와 vLLM 모델 등록 상태를 확인함.

## GPT 계열 테스트

```bash
curl -s http://localhost:8080/smoke-run-full \
  -H "Content-Type: application/json" \
  -d '{
    "vllm_base_url": "http://vllm-gpt-oss-120b-svc.slm-gpu.svc.cluster.local:8011/v1",
    "model": "openai/gpt-oss-120b",
    "features": ["models", "chat", "completions"],
    "chat_prompt": "정상 동작 여부를 한 문장으로 답하라.",
    "completion_prompt": "정상 동작 여부:",
    "max_tokens": 64,
    "temperature": 0
  }' | jq
```

무엇을 함: 모델 목록, chat completions, completions를 한 번에 호출하고 결과 JSON을 저장함.

## 임베딩 모델 테스트

```bash
curl -s http://localhost:8080/smoke-run-full \
  -H "Content-Type: application/json" \
  -d '{
    "vllm_base_url": "http://vllm-kure-v1-svc.slm-gpu.svc.cluster.local:8012/v1",
    "model": "nlpai-lab/KURE-v1",
    "features": ["models", "embeddings"],
    "embedding_input": "폐쇄망 SLM 서빙환경 스모크 테스트"
  }' | jq
```

무엇을 함: 임베딩 API를 호출하고 응답 벡터 차원을 `embedding_dimension`으로 저장함.

## 멀티모달 이미지 테스트

이미지 URL 방식:

```bash
curl -s http://localhost:8080/vllm/multimodal/chat \
  -H "Content-Type: application/json" \
  -d '{
    "vllm_base_url": "http://vllm-vl-svc.slm-gpu.svc.cluster.local:8014/v1",
    "model": "a.x-4.0-vl-light-8b",
    "prompt": "이미지 내용을 한 문장으로 설명하라.",
    "image_url": "http://<IMAGE_SERVER>/sample.png",
    "max_tokens": 128,
    "temperature": 0
  }' | jq
```

무엇을 함: 이미지 URL을 OpenAI chat content의 `image_url` 형식으로 vLLM에 전달함.

base64 방식:

```bash
IMAGE_B64="$(base64 -w 0 sample.png)"
curl -s http://localhost:8080/vllm/multimodal/chat \
  -H "Content-Type: application/json" \
  -d "{
    \"model\": \"a.x-4.0-vl-light-8b\",
    \"prompt\": \"이미지 내용을 한 문장으로 설명하라.\",
    \"image_base64\": \"${IMAGE_B64}\",
    \"mime_type\": \"image/png\",
    \"max_tokens\": 128,
    \"temperature\": 0
  }" | jq
```

무엇을 함: 로컬 이미지 파일을 data URL로 바꿔 vLLM 멀티모달 chat API에 전달함.

## 임의 vLLM Endpoint 테스트

```bash
curl -s http://localhost:8080/vllm/proxy \
  -H "Content-Type: application/json" \
  -d '{
    "vllm_base_url": "http://vllm-kure-v1-svc.slm-gpu.svc.cluster.local:8012/v1",
    "method": "GET",
    "endpoint": "/v1/models"
  }' | jq
```

무엇을 함: SmokeTest API에 명시하지 않은 vLLM endpoint도 수동으로 호출함.

## 환경 변수

| 변수 | 기본값 | 의미 |
|---|---|---|
| `VLLM_BASE_URL` | `http://localhost:8000` | GPU 서버 또는 K8s Service의 vLLM API 주소 |
| `VLLM_MODEL` | `openai/gpt-oss-120b` | 기본 호출 모델명 |
| `VLLM_API_KEY` | 빈 값 | vLLM API 인증키. 없으면 Authorization 헤더 생략 |
| `REQUEST_TIMEOUT_SECONDS` | `180` | vLLM API 호출 timeout |
| `RESULT_DIR` | `/app/results` | 결과 JSON 저장 경로 |

## 결과 파일

모든 테스트는 `save_result=true`일 때 `/app/results/*.json`으로 저장됨.

```bash
curl -s http://localhost:8080/results | jq
```

무엇을 함: 저장된 증적 JSON 목록을 확인함.
