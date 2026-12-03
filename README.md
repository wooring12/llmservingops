<div align="center">

# llmservingops

**폐쇄망(Air-Gap) 환경에서 LLM 추론 서빙과 GitOps 배포·보안 검증을 한 번에 운영하는 엔터프라이즈 LLMOps 저장소**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](./smoke/app/requirements.txt)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.139.0-009688?logo=fastapi&logoColor=white)](./smoke/app/app/main.py)
[![KServe](https://img.shields.io/badge/KServe-v0.19.0-326CE5?logo=kubernetes&logoColor=white)](./platform/kserve/README.md)
[![vLLM](https://img.shields.io/badge/vLLM-OpenAI%20Compatible-1f6feb?logo=nvidia&logoColor=white)](./serving/docker-compose.yml)
[![Argo CD](https://img.shields.io/badge/GitOps-Argo%20CD%20%2B%20Kustomize-EF7B4D?logo=argo&logoColor=white)](./cicd/argocd/README.md)
[![Rocky Linux](https://img.shields.io/badge/Base%20OS-Rocky%20Linux%209.8-10B981?logo=rockylinux&logoColor=white)](./platform/gpu-platform/README.md)

<br/>

<p>
  <a href="#quick-start">
    <img src="https://img.shields.io/badge/Quick%20Start-Serving%20%26%20Smoke-1f6feb?style=for-the-badge&logo=rocket&logoColor=white" alt="Quick Start"/>
  </a>
  <a href="#architecture">
    <img src="https://img.shields.io/badge/Architecture-Serving%20%26%20GitOps-8957e5?style=for-the-badge&logo=bookstack&logoColor=white" alt="Architecture"/>
  </a>
  <a href="./SECURITY.md">
    <img src="https://img.shields.io/badge/Security-Airgap%20Policy-238636?style=for-the-badge&logo=shield&logoColor=white" alt="Security Policy"/>
  </a>
</p>

[Demo](#demo) · [Tech Stack](#tech-stack) · [Architecture](#architecture) · [Key Features](#key-features) · [Installation](#download--installation) · [Quick Start](#quick-start) · [Project Structure](#project-structure) · [References](#references--inspirations)

</div>

---

## Demo

<div align="center">
  <img src="./docs/demo.gif" alt="llmservingops demo" width="100%"/>
</div>

외부 인터넷이 차단된 기업·금융권 환경에서도 안전하게 LLM을 서빙하고 배포할 수 있도록 만든 통합 운영 저장소입니다. **LiteLLM 라우팅·자동 전환(Fallback)**, **KServe + vLLM GPU 추론 서빙**, **5종 API 통합 스모크 테스트**, **Jenkins · Harbor · Argo CD 기반 오프라인 GitOps 파이프라인**, 그리고 **Trivy · SBOM · ModelScan 보안 검증 체계**를 즉시 재현 가능한 선언형 구성과 운영 가이드로 제공합니다.

---

## Tech Stack

<div align="center">

![Python](https://img.shields.io/badge/Python%203.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI%200.139-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![KServe](https://img.shields.io/badge/KServe%20v0.19-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo%20CD-EF7B4D?style=for-the-badge&logo=argo&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins%20JCasC-D24939?style=for-the-badge&logo=jenkins&logoColor=white)
![Harbor](https://img.shields.io/badge/Harbor%20OCI-60B932?style=for-the-badge&logo=harbor&logoColor=white)
![Docker](https://img.shields.io/badge/Docker%20Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Rocky Linux](https://img.shields.io/badge/Rocky%20Linux%209.8-10B981?style=for-the-badge&logo=rockylinux&logoColor=white)
![NVIDIA](https://img.shields.io/badge/GPU%20Operator%20v26.3.3-76B900?style=for-the-badge&logo=nvidia&logoColor=white)
![Trivy](https://img.shields.io/badge/Trivy%20%C2%B7%20SBOM%20%C2%B7%20ModelScan-1904DA?style=for-the-badge&logo=aquasecurity&logoColor=white)

</div>

---

## Architecture

<div align="center">
  <img src="./docs/architecture.svg" alt="llmservingops architecture" width="100%"/>
</div>

### 요청 및 제어 흐름

- **실시간 추론 흐름**: `Client → Ingress / Gateway → LiteLLM (:4000) → KServe Predictor (:80) → vLLM GPU Pod (:8000)`
  - **LiteLLM**은 서비스가 호출하는 논리 모델명(`helpnow-reasoning-v1` 등)을 실제 클러스터 내부 vLLM 엔드포인트로 연결하고, 장애나 지연 시 백업 모델로 자동 전환합니다.
  - **KServe Controller**는 선언된 `InferenceService` 명세에 맞춰 Predictor `Deployment`·`Service`·`Pod` 상태를 자동으로 유지합니다.
- **오프라인 GitOps 배포 흐름**: `Git → Jenkins 오프라인 빌드(--network=none) → Harbor Digest 등록 → Kustomize 오버레이 갱신 → Argo CD 배포`
  - 운영(PROD) 반영 시 이미지를 다시 빌드하지 않고, 개발(DEV)에서 검증된 `sha256` Digest만 그대로 승격해 실행 일관성을 보장합니다.
- **배포 후 자동 검증 흐름**: `운영자 → Smoke API (POST /smoke-run-full) → KServe Predictor → vLLM (/v1/models, chat, completions, embeddings, multimodal)`

> 세부 아키텍처 문서와 클러스터 실측 상태는 [아키텍처 안내](./docs/architecture/README.md) 및 [실행 상태 스냅샷](./docs/current-state/2026-08-07.md)에서 확인할 수 있습니다.

---

## Key Features

| 폐쇄망 LLM 운영 과제 | `llmservingops` 해결 방식 |
| :--- | :--- |
| **여러 서비스가 모델을 중복 적재해 GPU 메모리 부족** | `serving/` 중앙 vLLM OpenAI 호환 허브(`127.0.0.1:8100/v1`, `shared-vllm-qwen:8000`)로 모델 가중치를 단일 풀에서 공유 |
| **모델 장애·부하 시 서비스 코드 수정 없이 무중단 전환** | `platform/litellm/` 라우터 정책으로 대형 모델(`120B`) 장애 시 경량 모델(`20B`)로 자동 Fallback |
| **모델 배포 직후 다양한 API 기능의 일괄 점검 어려움** | `smoke/app/` FastAPI 서비스(`POST /smoke-run-full`)로 5종 OpenAI API를 한 번에 호출해 `성공 / 실패 / 지원 안 함`으로 깔끔하게 요약 |
| **외부 인터넷이 차단된 환경에서의 재현 가능한 빌드·배포** | Jenkins 오프라인 빌드(`--network=none --pull=false`), Harbor 불변 Digest 고정, Argo CD DEV 자동 동기화 / PROD 수동 승인 분리 |
| **GPU 노드 및 반입 자산의 공급망 보안 검증** | Rocky Linux 9.8 GPU Operator 재패키징(`platform/gpu-platform/`), Trivy · CycloneDX SBOM · ModelScan 결과와 체크섬 관리(`security/`, `airgap/`) |
| **운영 저장소 실수 커밋(비밀값·대용량 파일) 예방** | `automation/` 감시 스크립트가 Secret 탐지, 50 MiB 용량 검사, Kustomize 검증, 단위 테스트를 모두 통과한 변경만 안전하게 반영 |

---

## Download & Installation

별도 설치 바이너리 대신 선언형 매니페스트, Docker Compose 설정, FastAPI 스모크 검증 앱, 운영 Runbook을 바로 클론해 사용합니다.

```bash
# 1. 저장소 클론
git clone https://github.com/wooring12/llmservingops.git
cd llmservingops
```

### 구성 요소별 준비

- **중앙 vLLM 서빙 허브 (Docker Compose + NVIDIA GPU)**
  - Docker 네트워크(`llm-serving-net`)와 로컬 모델 가중치 경로(`HF_HUB_DIR`)를 준비한 뒤 `serving/docker-compose.yml`을 실행합니다 (`vllm/vllm-openai:v0.17.0`, `Qwen/Qwen3-8B`, `:8100`).
- **Smoke Test API (`smoke/app/`)**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r smoke/app/requirements.txt
  # 또는 오프라인 컨테이너 빌드
  cd smoke/app && docker build --build-arg APP_VERSION=0.1.1 -t slm-smoke-test-api:0.1.1 .
  ```
- **Kubernetes · KServe · Argo CD 플랫폼 (`platform/`, `cicd/`)**
  - 적용 전 `cicd/airgap/02_replacement_values.env.example`과 `cicd/gitops/` 내 예시 주소(`registry.example.invalid`)를 사내 Harbor 주소와 검증된 `sha256` Digest로 교체합니다.

---

## Quick Start

### 1. Smoke Test API 단위 테스트 및 환경 점검
```bash
PYTHONPATH=smoke/app python3 -m unittest discover -s smoke/app/tests -v
./cicd/runbooks/scripts/check_prerequisites.sh
```

### 2. 중앙 vLLM 서빙 허브 실행 및 테스트 (`serving/`)
```bash
./serving/scripts/start.sh          # Qwen/Qwen3-8B 컨테이너 백그라운드 실행 (127.0.0.1:8100)
./serving/scripts/status.sh         # 컨테이너 상태, /v1/models 응답, GPU 메모리 점검
python3 ./serving/scripts/test_chat.py
```

### 3. KServe 3종 모델 배포 및 5-Probe 통합 검증
```bash
# KServe LLM / VLM / Embedding (각 2 Replica) 및 Smoke Pod 배포
kubectl apply -f platform/kserve/labs/three-model-smoke/namespaces.yaml
kubectl apply -f platform/kserve/labs/three-model-smoke/models.yaml
kubectl apply -f platform/kserve/labs/three-model-smoke/smoke.yaml

# Smoke API 헬스체크 및 5종 API 일괄 검증
curl -s http://127.0.0.1:8080/health | jq
curl -s http://127.0.0.1:8080/smoke-run-full \
  -H 'Content-Type: application/json' \
  -d '{"vllm_base_url": "http://smoke-llm-predictor.slm-smoke-models.svc.cluster.local/v1", "model": "slm-smoke-llm"}' | jq
```

### 4. GitOps Kustomize 렌더링 및 변경 사전 검증 (`automation/`)
```bash
kustomize build cicd/gitops/overlays/airnd-dev
kustomize build cicd/gitops/overlays/airnd-prod
./automation/auto_sync_once.sh
```

---

## Project Structure

```text
llmservingops/
├── airgap/                         # 폐쇄망 반입 목록(TSV), SHA-256 체크섬, 복원 Runbook
├── automation/                     # 변경 감지 · 사전 보안/테스트 검증 · 자동 동기화 스크립트
├── cicd/
│   ├── airgap/                     # 폐쇄망 자산 치환 가이드 및 non-root 베이스 Dockerfile
│   ├── argocd/                     # AppProject, DEV(자동 Sync) / PROD(수동 Sync) 매니페스트
│   ├── gitops/                     # Kustomize base & overlays (airnd-dev, airnd-prod)
│   ├── jenkins/                    # Jenkins JCasC(casc.yaml), Dockerfile, 오프라인 플러그인 목록
│   ├── platform/                   # Namespace, RBAC, NetworkPolicy(default-deny / ingress / egress)
│   ├── runbooks/                   # 초기 구축 · DEV→PROD 승격 · 롤백 · 장애 대응 Runbook
│   └── security/                   # 변경 승인서 템플릿, 이미지/네트워크/RBAC 매트릭스, 점검표
├── docs/
│   ├── architecture/               # 요청/배포/Smoke 경로 문서, 보고서, 다이어그램
│   ├── current-state/              # 클러스터 실측 상태 스냅샷 (2026-08-07)
│   ├── decisions/                  # 모델 카탈로그(YAML) 및 플랫폼 아키텍처 결정 기록
│   └── history/                    # LiteLLM 설치 · Fallback 실험 · 운영 이력
├── evidence/selector-persistence/  # Kubernetes Service Selector / EndpointSlice 검증 증적
├── livewiki/                       # 아키텍처 개요, 모듈 다이어그램(Mermaid), 빠른 시작 문서
├── platform/
│   ├── gpu-platform/               # Rocky Linux 9.8 GPU Operator v26.3.3 재패키징 · Trivy 리포트
│   ├── kserve/                     # KServe v0.19.0 설치 프로파일, Smoke 실험, Fallback 기준 구성
│   └── litellm/                    # LiteLLM Proxy config.yaml(120B→20B fallback), Kustomize 배포
├── security/                       # Trivy 취약점 스캔, ModelScan 판정 결과, CycloneDX SBOM 요약
├── serving/                        # 중앙 vLLM 서빙 허브(docker-compose.yml, 실행·점검 스크립트)
├── smoke/app/                      # FastAPI Smoke Test API 0.1.1 (/health, /smoke-run-full), 테스트
└── SECURITY.md                     # Git 반입/제외 보안 경계 및 커밋 전 검증 기준
```

---

## References & Inspirations

| 분류 | 레퍼런스 | 저장소 내 적용 영역 |
| :--- | :--- | :--- |
| **LLM Inference Engine** | [vLLM](https://github.com/vllm-project/vllm) | `serving/docker-compose.yml` (`vllm/vllm-openai:v0.17.0`) 및 Rocky 9.8 vLLM Predictor 런타임 |
| **Model Serving Control Plane** | [KServe](https://kserve.github.io/website/) | `platform/kserve/` `InferenceService` 선언, Controller v0.19.0 설치 프로파일 및 Smoke 실험 |
| **LLM Gateway & Router** | [LiteLLM](https://docs.litellm.ai/) | `platform/litellm/fallback-reference/` 논리 Model ID 라우팅 및 120B → 20B Fallback 정책 |
| **Smoke Test API** | [FastAPI](https://fastapi.tiangolo.com/) · [HTTPX](https://www.python-httpx.org/) · [Uvicorn](https://www.uvicorn.org/) | `smoke/app/` 비동기 5종 OpenAI API 검증 서버 (`/health`, `/smoke-run-full`) |
| **GitOps & Manifests** | [Argo CD](https://argo-cd.readthedocs.io/) · [Kustomize](https://kustomize.io/) | `cicd/argocd/`, `cicd/gitops/` 환경별(DEV/PROD) Digest 오버레이 및 선언형 동기화 |
| **Offline CI & Registry** | [Jenkins JCasC](https://www.jenkins.io/projects/jcasc/) · [Harbor](https://goharbor.io/) | `cicd/jenkins/`, `smoke/app/Jenkinsfile` `--network=none` 빌드 및 불변 Digest 적재 |
| **GPU & Supply-Chain Security** | [NVIDIA GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/index.html) · [Trivy](https://trivy.dev/) · [ModelScan](https://github.com/protectai/modelscan) | `platform/gpu-platform/` Rocky 9.8 재패키징 및 `security/` 취약점·SBOM·모델 스캔 증적 |

---

## License

현재 이 저장소에는 별도의 `LICENSE` 파일이 포함되어 있지 않습니다. 저장소 반입 가능 항목과 민감 정보·바이너리 제외 기준은 [SECURITY.md](./SECURITY.md)를 따릅니다.
