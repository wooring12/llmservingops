# SLM 폐쇄망 반입 전체 매뉴얼



## 4. 외장하드 복사 후 무결성 검증

### Linux 또는 WSL/Git Bash 기준

외장하드에 복사된 디렉토리로 이동합니다.

```bash
cd /mnt/e/SLM_IMPORT/EXPORT_NO_GPT_OSS_MODEL_20260714
sha256sum -c checksums/SHA256SUMS.txt
```

모델 파일만 따로 검증하려면:

```bash
sha256sum -c checksums/models_no_gpt_oss.SHA256SUMS.txt
```

정상이라면 모든 줄이 `OK` 또는 시스템 언어에 따라 `성공`으로 표시됩니다.

### 내부망 서버 반입 후 검증

내부망 서버에 복사한 뒤에도 동일하게 실행합니다.

```bash
cd /data/slm_import/EXPORT_NO_GPT_OSS_MODEL_20260714
sha256sum -c checksums/SHA256SUMS.txt
```

실패가 1개라도 있으면 해당 파일은 다시 복사해야 합니다.

## 5. 내부망 컨테이너 로드 및 테스트 절차

아래 예시는 내부망 서버에서 export 디렉토리를 `/data/slm_import/EXPORT_NO_GPT_OSS_MODEL_20260714`에 복사했다고 가정합니다.

```bash
export IMPORT=/data/slm_import/EXPORT_NO_GPT_OSS_MODEL_20260714
```

### 5.1 이미지 로드

```bash
docker load -i $IMPORT/images/rocky98-vllm_0.23.0-py31212-pip-removed.tar
docker load -i $IMPORT/images/slm-smoke-test-api_0.3-vllm-dynamic-pip-removed.tar
```

확인:

```bash
docker images | grep -E 'rocky98-vllm|slm-smoke-test-api'
```

### 5.2 기존 컨테이너 정리

```bash
docker rm -f rocky98-vllm023 vllm-kure-v1 vllm-kf-deberta-base 2>/dev/null || true
```

### 5.3 GPT-OSS-120B 모델 배치

현재 export 묶음에는 GPT-OSS-120B 모델 본체가 없습니다.

로컬 PC에서 별도로 받은 GPT-OSS-120B 모델은 내부망 반입 후 다음 위치에 둡니다.

```text
$IMPORT/models/gpt-oss-120b
```

또는 기존 서버에서 사용한 이름을 그대로 유지할 경우:

```text
$IMPORT/models/openai__gpt-oss-120b-complete
```

아래 명령은 `$IMPORT/models/gpt-oss-120b` 기준입니다.

### 5.4 GPT-OSS-120B vLLM 실행

GPU 2,3을 GPT 모델에 배정하는 예시입니다.

```bash
docker run -d \
  --name rocky98-vllm023 \
  --gpus '"device=2,3"' \
  -p 8000:8000 \
  -v $IMPORT/models/gpt-oss-120b:/models/gpt-oss-120b:ro \
  rocky98-vllm:0.23.0-py31212-pip-removed \
  serve /models/gpt-oss-120b \
  --host 0.0.0.0 \
  --port 8000 \
  --trust-remote-code \
  --served-model-name openai/gpt-oss-120b \
  --tensor-parallel-size 2 \
  --max-model-len 4096 \
  --gpu-memory-utilization 0.85
```

### 5.5 KURE-v1 vLLM 임베딩 실행

```bash
docker run -d \
  --name vllm-kure-v1 \
  --gpus '"device=0"' \
  -p 8011:8000 \
  -v $IMPORT/models/KURE-v1:/models/KURE-v1:ro \
  rocky98-vllm:0.23.0-py31212-pip-removed \
  serve /models/KURE-v1 \
  --host 0.0.0.0 \
  --port 8000 \
  --trust-remote-code \
  --runner pooling \
  --served-model-name nlpai-lab/KURE-v1 \
  --dtype float16 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.20
```

### 5.6 kf-deberta-base vLLM 임베딩 실행

주의: 실제 vLLM 실행에는 원본 `kf-deberta-base`가 아니라 `kf-deberta-base-vllm-encoder`를 사용합니다.

```bash
docker run -d \
  --name vllm-kf-deberta-base \
  --gpus '"device=1"' \
  -p 8012:8000 \
  -v $IMPORT/models/kf-deberta-base-vllm-encoder:/models/kf-deberta-base-vllm-encoder:ro \
  rocky98-vllm:0.23.0-py31212-pip-removed \
  serve /models/kf-deberta-base-vllm-encoder \
  --host 0.0.0.0 \
  --port 8000 \
  --trust-remote-code \
  --runner pooling \
  --model-impl transformers \
  --served-model-name kakaobank/kf-deberta-base \
  --dtype float16 \
  --max-model-len 512 \
  --gpu-memory-utilization 0.20
```

### 5.7 서버 기동 확인

```bash
docker ps
```

```bash
curl http://127.0.0.1:8000/v1/models
curl http://127.0.0.1:8011/v1/models
curl http://127.0.0.1:8012/v1/models
```

### 5.8 스모크 테스트

GPT:

```bash
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openai/gpt-oss-120b",
    "messages": [{"role":"user","content":"정상 동작 여부를 한 문장으로 답하세요."}],
    "max_tokens": 64,
    "temperature": 0
  }' | jq .
```

KURE-v1:

```bash
curl -s http://127.0.0.1:8011/v1/embeddings \
  -H "Content-Type: application/json" \
  -d '{
    "model": "nlpai-lab/KURE-v1",
    "input": "폐쇄망 SLM 서빙환경 스모크 테스트"
  }' | jq '.data[0].embedding | length'
```

### 5.9 SmokeTest API 컨테이너 실행

SmokeTest API는 0.3부터 요청마다 `vllm_base_url`을 다르게 줄 수 있습니다.

```bash
docker run -d \
  --name slm-smoke-test-api \
  -p 8080:8080 \
  -e VLLM_BASE_URL=http://127.0.0.1:8000/v1 \
  -e VLLM_MODEL=openai/gpt-oss-120b \
  -e RESULT_DIR=/app/results \
  -v /data/slm-smoke-results:/app/results \
  slm-smoke-test-api:0.3-vllm-dynamic-pip-removed
```

GPT:

```bash
curl -s http://127.0.0.1:8080/smoke-run-full \
  -H "Content-Type: application/json" \
  -d '{
    "vllm_base_url": "http://127.0.0.1:8000/v1",
    "model": "openai/gpt-oss-120b",
    "features": ["models", "chat"],
    "chat_prompt": "정상 동작 여부를 한 문장으로 답하라.",
    "max_tokens": 64,
    "temperature": 0
  }' | jq
```

KURE-v1:

```bash
curl -s http://127.0.0.1:8080/smoke-run-full \
  -H "Content-Type: application/json" \
  -d '{
    "vllm_base_url": "http://127.0.0.1:8011/v1",
    "model": "nlpai-lab/KURE-v1",
    "features": ["models", "embeddings"],
    "embedding_input": "폐쇄망 SLM 서빙환경 스모크 테스트"
  }' | jq
```

Kubernetes Pod 내부 실행 예:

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

정상값:

```text
1024
```

kf-deberta-base:

```bash
curl -s http://127.0.0.1:8012/v1/embeddings \
  -H "Content-Type: application/json" \
  -d '{
    "model": "kakaobank/kf-deberta-base",
    "input": "폐쇄망 SLM 서빙환경 스모크 테스트"
  }' | jq '.data[0].embedding | length'
```

정상값:

```text
768
```

### 5.9 로그 확인

```bash
docker logs --tail 100 rocky98-vllm023
docker logs --tail 100 vllm-kure-v1
docker logs --tail 100 vllm-kf-deberta-base
```

GPU 메모리 확인:

```bash
nvidia-smi
```

## 6. GPT-OSS-120B 포함 최종 권장 디렉토리 구조

로컬 PC에서 GPT-OSS-120B까지 같이 관리한다면 아래 구조를 권장합니다.

```text
SLM_IMPORT_20260714/
├── images/
│   ├── rocky98-vllm_0.23.0-py31212-pip-removed.tar
│   └── slm-smoke-test-api_0.3-vllm-dynamic-pip-removed.tar
├── models/
│   ├── gpt-oss-120b/
│   ├── KURE-v1/
│   ├── kf-deberta-base/
│   └── kf-deberta-base-vllm-encoder/
├── trivy/
├── sbom/
├── reports/
├── model_security_reports/
│   ├── gpt-oss-120b/
│   ├── KURE-v1/
│   ├── kf-deberta-base/
│   └── kf-deberta-base-vllm-encoder/
├── results/
│   └── 20260713_smoke_3models/
├── runbook/
├── checksums/
│   ├── SHA256SUMS.txt
│   └── models_no_gpt_oss.SHA256SUMS.txt
├── CONTENTS.files.tsv
├── CONTENTS.dirs.txt
└── README.md
```

현재 서버에 준비된 export 묶음은 GPT-OSS-120B 모델 본체를 제외한 버전입니다.

```text
/data4/slm_image/EXPORT_NO_GPT_OSS_MODEL_20260714
```

GPT-OSS-120B를 로컬에서 따로 받은 뒤에는 `models/gpt-oss-120b/` 아래에 배치하고, 최종 통합본에서 체크섬을 새로 생성하는 것을 권장합니다.

```bash
cd SLM_IMPORT_20260714
find . -type f ! -path './checksums/SHA256SUMS.txt' -print0 | sort -z | xargs -0 sha256sum > checksums/SHA256SUMS.txt
sha256sum -c checksums/SHA256SUMS.txt
```

## 7. 초도 반입 체크리스트

처음 수행할 때는 아래 순서대로 하나씩 체크합니다.

```text
[ ] 외장하드 파일시스템이 대용량 파일을 지원하는지 확인
[ ] export 디렉토리를 외장하드에 복사
[ ] 외장하드에서 SHA256 검증
[ ] 내부망 서버로 복사
[ ] 내부망 서버에서 SHA256 재검증
[ ] docker load로 이미지 2개 적재
[ ] docker images에서 이미지 태그 확인
[ ] 모델 디렉토리 경로 확인
[ ] GPT vLLM 컨테이너 실행
[ ] KURE-v1 vLLM 컨테이너 실행
[ ] kf-deberta-base vLLM 컨테이너 실행
[ ] /v1/models 3개 포트 확인
[ ] chat/completions 테스트
[ ] embeddings 1024 확인
[ ] embeddings 768 확인
[ ] docker logs와 nvidia-smi 캡처
```

## 8. 실패 시 우선 확인

### 컨테이너가 바로 종료됨

```bash
docker logs 컨테이너명
```

대부분 원인은 모델 경로 오타, GPU device 번호 오류, 메모리 부족입니다.

### curl 연결 실패

```bash
docker ps
ss -lntp | grep -E '8000|8011|8012'
```

컨테이너가 떠 있는지, 포트가 열렸는지 확인합니다.

### embedding 모델이 generate처럼 동작하지 않음

정상입니다. KURE-v1과 kf-deberta-base는 `/v1/chat/completions`가 아니라 `/v1/embeddings`로 호출해야 합니다.

### kf-deberta-base 원본으로 실행 실패

원본은 `DebertaV2ForMaskedLM` 구조입니다. vLLM 임베딩 서빙에는 `kf-deberta-base-vllm-encoder`를 사용해야 합니다.

## 9. 최종 판단

반입 가능성을 주장하려면 다음 증적이 함께 있어야 합니다.

- 이미지 tar
- 이미지 SBOM
- 이미지 Trivy 결과
- 모델 BOM
- 모델 modelscan 결과
- GPT-OSS-120B garak 결과
- SHA256SUMS
- 내부망 기동 로그
- `/v1/models` 응답
- 실제 chat/embedding smoke test 응답

현재 export 묶음은 GPT-OSS-120B 모델 본체를 제외한 위 산출물을 포함합니다.
