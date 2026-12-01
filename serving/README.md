# 중앙 AI 모델 서빙 허브 (Central Model Serving Hub)

전사 개발 서비스(GitLab 프로젝트)들이 공통으로 호출하는 **중앙 vLLM / OpenAI 호환 추론 서빙 허브**입니다.

개별 프로젝트에서 대용량 모델 가중치(safetensors)를 로컬로 복사하거나 파이썬 메모리에 각자 올리지 않고, 본 중앙 허브의 엔드포인트를 표준 OpenAI SDK / LangChain / LlamaIndex를 통해 호출합니다.

---

## 1. 서빙 모델 및 엔드포인트 정보

- **공통 도커 네트워크**: `llm-serving-net` (외부 브리지 네트워크)
- **가중치 적재 위치**: `/srv/llm/huggingface/hub` (호스트 단일 가중치 풀)
- **할당 가속기**: NVIDIA A100 80GB (기본: GPU 0)
- **서빙 모델**: `Qwen/Qwen3-8B` (서빙 포트: `8100`)

### 접속 엔드포인트
- **호스트 직접 접속**:
  - Base URL: `http://127.0.0.1:8100/v1`
  - API Key: `none` (내부 폐쇄망)
- **Docker 컨테이너 내부 접속 (`llm-serving-net`)**:
  - Base URL: `http://shared-vllm-qwen:8000/v1`
  - API Key: `none`

---

## 2. 각 개발 서비스 연동 코드 예제

### Python (OpenAI SDK / LangChain)
```python
from openai import OpenAI

# 중앙 서빙 엔드포인트 연결 (호스트: 8100, 도커 내부: shared-vllm-qwen:8000)
client = OpenAI(
    base_url="http://127.0.0.1:8100/v1",
    api_key="none"
)

response = client.chat.completions.create(
    model="Qwen/Qwen3-8B",
    messages=[
        {"role": "system", "content": "너는 데이터 분석 도우미야."},
        {"role": "user", "content": "야구와 금융 RAG 시스템의 장점을 한 문장으로 말해줘."}
    ],
    temperature=0.3
)

print(response.choices[0].message.content)
```

### 환경 변수 (.env) 표준
```bash
OPENAI_API_BASE=http://shared-vllm-qwen:8000/v1
OPENAI_API_KEY=none
MODEL_NAME=Qwen/Qwen3-8B
```

---

## 3. 운영 및 테스트 스크립트

- **서버 시작**:
  ```bash
  ./serving/scripts/start.sh
  ```
- **상태 점검**:
  ```bash
  ./serving/scripts/status.sh
  ```
- **추론 엔드투엔드 검증**:
  ```bash
  ./serving/scripts/test_chat.py
  ```
- **서버 중지**:
  ```bash
  ./serving/scripts/stop.sh
  ```
