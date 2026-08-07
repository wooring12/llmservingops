# SLM Image Import Export Bundle

생성일: 2026-07-14 KST
갱신일: 2026-07-21 KST

## 목적

외장하드 반출 및 폐쇄망 반입을 위한 vLLM 서빙 이미지, 스모크 테스트 이미지, 소형 모델, 보안 점검 산출물 묶음입니다.

## 포함 대상

- Docker image tar
  - `images/rocky98-vllm_0.23.0-py31212-pip-removed.tar`
  - `images/slm-smoke-test-api_0.3-vllm-dynamic-pip-removed.tar`
- Image SBOM
  - `sbom/`
- Image Trivy vulnerability reports
  - `trivy/`
- Image hardening/security reports
  - `reports/`
- Runbook
  - `runbook/`
- Smoke test evidence
  - `results/20260713_smoke_3models/`
- Included model directories
  - `models/KURE-v1`
  - `models/kf-deberta-base`
  - `models/kf-deberta-base-vllm-encoder`
- Model security reports
  - `model_security_reports/gpt-oss-120b`
  - `model_security_reports/KURE-v1`
  - `model_security_reports/kf-deberta-base`
  - `model_security_reports/kf-deberta-base-vllm-encoder`

## 명시적 제외 대상

`openai/gpt-oss-120b` 실제 모델 디렉토리는 이 묶음에 포함하지 않았습니다.

즉, 아래와 같은 대용량 모델 본체는 없습니다.

```text
models/gpt-oss-120b
models/openai__gpt-oss-120b-complete
```

단, GPT-OSS-120B에 대한 보안 점검 증적은 포함했습니다.

```text
model_security_reports/gpt-oss-120b/
```

## SmokeTest 이미지 갱신 내용

`slm-smoke-test-api`는 2026-07-21 기준 `0.3-vllm-dynamic-pip-removed`로 교체했습니다.

- Rocky Linux 9.8 기반
- 실행 가능한 `pip`, `pip3`, `uv`, `wheel` 명령 제거
- `python -m pip` 비활성화
- 요청 바디의 `vllm_base_url`로 매번 다른 vLLM Service DNS/포트 호출 가능
- `chat/completions`, `completions`, `embeddings`, `multimodal chat`, `proxy`, `smoke-run-full` 지원
- Trivy 취약점 점검 결과 0건

## kf-deberta-base-vllm-encoder 설명

`kf-deberta-base-vllm-encoder`는 Hugging Face에서 별도로 받은 모델이 아니라, `kakaobank/kf-deberta-base` 원본을 vLLM `/v1/embeddings` 서빙에 맞게 구성한 encoder-only 복사본입니다.

변경 내용은 다음과 같습니다.

- `config.json`의 `architectures`를 `TransformersEmbeddingModel`로 변경
- `pytorch_model.bin`에서 `cls.predictions.*` MLM head 가중치 제거
- `vllm_encoder_checkpoint_filter.json` 생성

원본 모델은 `models/kf-deberta-base`에 보존되어 있습니다.

## 검수 파일

- 전체 파일 목록: `CONTENTS.files.tsv`
- 디렉토리 목록: `CONTENTS.dirs.txt`
- 생성 메타데이터: `EXPORT_METADATA.tsv`
- 체크섬: `checksums/SHA256SUMS.txt`
- 체크섬 검증 결과: `checksums/sha256_verify.log`

## 복사 대상 경로

외장하드로 옮길 때는 이 디렉토리 전체를 복사하면 됩니다.

```text
/data4/slm_image/EXPORT_NO_GPT_OSS_MODEL_20260714
```
