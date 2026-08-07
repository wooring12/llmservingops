# Rocky 9.8 vLLM Server

Smoke Test API와 함께 검증한 Rocky Linux 9.8 기반 vLLM 서버 구성입니다.

## 구성

| 항목 | 값 |
|---|---|
| Base OS | Rocky Linux 9.8 |
| Python | 3.12.12 |
| vLLM | 0.23.0+cu129 |
| Torch | 2.11.0+cu129 |
| CUDA Runtime | 12.9 |
| 이미지 태그 | `rocky98-vllm:0.23.0-py31212` |
| 기본 모델 | `/data4/202520153huggingface/models/Qwen__Qwen3.5-9B` |

## 빌드

```bash
./scripts/build_image.sh
```

## 서빙

```bash
./scripts/run_server.sh
```

기본값은 GPU 1번, 포트 8000, `--gpu-memory-utilization 0.80`입니다.

## 이미지 tar 저장

```bash
./scripts/save_image.sh
```

저장 위치는 `../artifacts/image-tars/`, 체크섬 위치는 `../artifacts/checksums/`입니다.

## 검증

```bash
./scripts/test_server.sh
```

## 주요 옵션

| 변수 | 기본값 | 의미 |
|---|---|---|
| `IMAGE_TAG` | `rocky98-vllm:0.23.0-py31212` | vLLM Docker 이미지 |
| `CONTAINER_NAME` | `rocky98-vllm023` | 컨테이너 이름 |
| `GPU_DEVICE` | `1` | 사용할 GPU 번호 |
| `HOST_PORT` | `8000` | 호스트 포트 |
| `MODEL_HOST_PATH` | `/data4/202520153huggingface/models/Qwen__Qwen3.5-9B` | 호스트 모델 경로 |
| `MODEL_CONTAINER_PATH` | `/models/Qwen__Qwen3.5-9B` | 컨테이너 모델 경로 |
| `MAX_MODEL_LEN` | `2048` | vLLM max model length |
| `GPU_MEMORY_UTILIZATION` | `0.80` | vLLM GPU 메모리 예약 비율 |

## 확인된 이슈와 조치

| 문제 | 원인 | 조치 |
|---|---|---|
| `libcudart.so.13` 없음 | PyPI 기본 vLLM wheel이 CUDA 13 런타임을 요구 | vLLM `0.23.0+cu129` wheel 직접 설치 |
| `Could not find nvcc` | FlashInfer sampler가 `/usr/local/cuda` 기준으로 nvcc 탐색 | `VLLM_USE_FLASHINFER_SAMPLER=0` 적용 |
| GPU memory 부족 | 기본 `gpu-memory-utilization=0.92`가 현재 free memory보다 큼 | `--gpu-memory-utilization 0.80` 적용 |
