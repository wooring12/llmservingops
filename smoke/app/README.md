# SLM Smoke Test API

KServe가 관리하는 vLLM OpenAI-compatible API를 종합 검증하는 FastAPI 컨테이너임.

## 외부 API

| API | 용도 |
|---|---|
| `GET /health` | Smoke App 자체 생존 및 빌드 정보 확인 |
| `POST /smoke-run-full` | 한 모델에 models, LLM, completion, embedding, VLM 검사를 모두 실행 |

`/smoke-run-full`은 대상 모델 분류와 무관하게 다음 순서로 모두 호출함.

1. `GET /v1/models`
2. `POST /v1/chat/completions`
3. `POST /v1/completions`
4. `POST /v1/embeddings`
5. 이미지가 포함된 `POST /v1/chat/completions`

각 결과는 `PASS`, `FAIL`, `UNSUPPORTED`로 정리하고 하나의 JSON 응답과 결과 파일로 반환함. 한 검사에서 오류가 발생해도 나머지 검사를 계속 수행함.

## 필수 요청값

| 필드 | 의미 |
|---|---|
| `vllm_base_url` | 검사할 KServe Predictor Service의 vLLM API 주소 |
| `model` | 대상 vLLM의 `--served-model-name`과 일치하는 Model ID |

프롬프트, 임베딩 문장, VLM 테스트 이미지는 기본값이 들어 있음. 필요할 때만 요청 바디에서 덮어씀.

```bash
curl -s \
  http://slm-smoke-cicd-lab.slm-cicd-lab.svc.cluster.local:8080/smoke-run-full \
  -H 'Content-Type: application/json' \
  -d '{
    "vllm_base_url": "http://gpt-oss-120b-predictor.slm-gpu.svc.cluster.local/v1",
    "model": "openai/gpt-oss-120b"
  }' | jq
```

선택 입력까지 지정하는 예시:

```bash
curl -s \
  http://slm-smoke-cicd-lab.slm-cicd-lab.svc.cluster.local:8080/smoke-run-full \
  -H 'Content-Type: application/json' \
  -d '{
    "vllm_base_url": "http://model-predictor.slm-gpu.svc.cluster.local/v1",
    "model": "served-model-id",
    "chat_prompt": "정상 동작 여부를 한 문장으로 답변해 주세요.",
    "completion_prompt": "정상 동작 여부:",
    "embedding_input": "임베딩 테스트 문장",
    "image_url": "http://internal-image-service/sample.png",
    "temperature": 0,
    "max_tokens": 256,
    "save_result": true
  }' | jq
```

`image_url`이 없으면 앱에 포함된 Mermaid 흐름도 PNG를 Base64 Data URL로 변환해 VLM
검사에 사용함. 실행 중에는 외부 이미지 주소를 호출하지 않음.

## 결과 형식

```json
{
  "target": {
    "vllm_base_url": "http://model-predictor.slm-gpu.svc.cluster.local/v1",
    "model": "served-model-id"
  },
  "overall_success": true,
  "overall_status": "성공(일부 기능 지원 안 함)",
  "summary_message": "총 5개 검사: 성공 3개, 실패 0개, 지원 안 함 2개",
  "counts": {
    "total": 5,
    "passed": 3,
    "failed": 0,
    "unsupported": 2
  },
  "passed_features": ["models", "chat", "completions"],
  "failed_features": [],
  "unsupported_features": ["embeddings", "multimodal_chat"],
  "checks": [
    {
      "feature": "chat",
      "feature_name": "채팅 응답",
      "status": "성공",
      "message": "채팅 응답 검사에 성공했습니다. HTTP 상태 코드: 200.",
      "http_status": 200,
      "output": {"content": "정상 동작 중입니다."},
      "error": null
    }
  ],
  "result_path": "/app/results/smoke_run_full_YYYYMMDD_HHMMSS_ID.json"
}
```

`overall_success`는 다음 조건을 모두 만족할 때 `true`임.

- `/v1/models`에서 요청한 Model ID가 확인됨
- chat, completions, embeddings, multimodal chat 중 하나 이상 성공
- `FAIL` 검사가 없음

각 검사 결과는 `성공`, `실패`, `지원 안 함`으로 표시함. 실패 시 HTTP 상태 코드와
원본 오류를 함께 보여주며, 모델이 원래 제공하지 않는 기능의 명시적인 오류는
`지원 안 함`으로 분리함.

## 상태 확인

```bash
curl -s http://slm-smoke-cicd-lab.slm-cicd-lab.svc.cluster.local:8080/health | jq
```

`build_revision`과 `build_message`로 실제 배포된 Git 커밋과 빌드 정보를 확인할 수 있음.

## 이미지 빌드

```bash
cd smoke/app
docker build --build-arg APP_VERSION=0.1.1 -t slm-smoke-test-api:0.1.1 .
```

## 환경 변수

| 변수 | 기본값 | 의미 |
|---|---|---|
| `VLLM_API_KEY` | 빈 값 | vLLM 인증키. 값이 있으면 Authorization 헤더에 사용 |
| `REQUEST_TIMEOUT_SECONDS` | `180` | 각 vLLM API 호출 timeout |
| `RESULT_DIR` | `/app/results` | 종합 결과 JSON 저장 경로 |

`vllm_base_url`과 `model`은 잘못된 기본 모델을 검사하는 일을 막기 위해 `/smoke-run-full` 요청마다 필수로 받음.

## 런타임 기준

현재 배포 이미지 기준:

- Python `3.12.12`
- FastAPI `0.139.0`
- Pydantic `2.13.4`
- HTTPX `0.28.1`
