<div align="center">

# llmservingops

**폐쇄망(Air-Gap) 환경의 LiteLLM · KServe · vLLM 추론 서빙과 GitOps 배포·보안 검증 파이프라인을 통합 관리하는 운영 저장소**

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

`llmservingops`는 폐쇄망 Kubernetes 및 단일 GPU 호스트 환경에서 **LiteLLM 논리 모델 라우팅/Fallback · KServe `InferenceService` · Rocky Linux 9.8 기반 vLLM 런타임 · FastAPI 5종 프로브 Smoke Test API · Jenkins/Harbor/Argo CD 오프라인 CI/CD · SBOM/Trivy/ModelScan 보안 증적**을 선언형 매니페스트와 재현 가능한 Runbook으로 함께 관리합니다.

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

### 요청 및 제어 경로

- **온라인 추론 경로**: `외부 Client → L4 / Ingress / Gateway → LiteLLM Service(:4000) → KServe Predictor Service(:80) → Ready vLLM Predictor Pod(:8000) → GPU · 모델 가중치`
  - **LiteLLM**은 논리 Model ID(`helpnow-reasoning-v1` 등)를 실제 vLLM Model ID 및 Cluster DNS로 매핑하고 정책 기반 Fallback을 수행합니다.
  - **KServe Controller**는 요청 경로 바깥에서 `InferenceService` 선언을 Predictor `Deployment` · `Service` · `Pod`로 조정(Reconcile)합니다.
- **배포 · GitOps 제어 경로**: `Git → Jenkins (--network=none 오프라인 빌드 & 테스트) → Harbor Digest 확정 → Kustomize Overlay 갱신 → Argo CD Sync → KServe Reconcile`
  - PROD 승격 시 이미지를 재빌드하지 않고 DEV에서 검증된 불변 `sha256` Digest만 승격합니다.
- **내부 Smoke 검증 경로**: `운영자 → Smoke Service (POST /smoke-run-full) → KServe Predictor Service → vLLM Pod (/v1/models, chat, completions, embeddings, multimodal)`

> 상세 다이어그램 분류와 클러스터 실행 스냅샷은 [아키텍처 안내](./docs/architecture/README.md) 및 [실행 상태 스냅샷](./docs/current-state/2026-08-07.md)을 참고하세요.

---

## Key Features

| 폐쇄망 LLM 서빙 운영 과제 | `llmservingops` 해결 방식 |
| :--- | :--- |
| 다수 서비스가 모델 가중치를 중복 적재해 GPU 메모리 고갈 | `serving/` 중앙 vLLM OpenAI 호환 허브(`127.0.0.1:8100/v1`, `shared-vllm-qwen:8000`)로 단일 풀 공유 |
| 모델 장애·지연 시 클라이언트 코드 수정 없이 자동 전환 필요 | `platform/litellm/` Router `fallbacks` 설정으로 120B → 20B 논리 모델 Fallback 기준 구성 제공 |
| LLM · VLM · Embedding 모델 배포 후 기능별 정상 동작 일괄 점검 어려움 | `smoke/app/` FastAPI 서비스의 `POST /smoke-run-full`로 5종 API를 호출하고 `성공` / `실패` / `지원 안 함`으로 정규화 |
| 외부 네트워크 차단 환경에서의 컨테이너 빌드 · 재현성 확보 | Jenkins `Jenkinsfile` (`--network=none --pull=false`) + Harbor Digest 고정 + DEV 자동 Sync / PROD 수동 승인 Argo CD 분리 |
| Rocky Linux 9.8 GPU 노드 및 폐쇄망 반입 아티팩트 보안 검증 | Rocky 9.8 GPU Operator 재패키징(`platform/gpu-platform/`), Trivy · CycloneDX SBOM · ModelScan 판정 결과 및 SHA-256 체크섬 보관(`security/`, `airgap/`) |
| 저장소 변경 시 비밀값/대용량 파일 오커밋 방지 | `automation/` `inotify` 감시 스크립트에서 Secret · 50 MiB 초과 파일 · Kustomize dry-run · Smoke 단위 테스트 통과 후 자동 커밋 |

---

## Download & Installation

이 저장소는 실행 바이너리 릴리스 대신 선언형 매니페스트, Docker Compose, Python FastAPI Smoke App 및 운영 Runbook을 제공합니다.

```bash
# 1. 저장소 클론
git clone https://github.com/wooring12/llmservingops.git
cd llmservingops
```

### 구성 요소별 설치

- **중앙 vLLM 서빙 허브 (Docker Compose + NVIDIA Runtime)**
  - Docker 네트워크(`llm-serving-net`)와 모델 가중치 디렉터리(`HF_HUB_DIR`) 준비 후 `serving/docker-compose.yml` 기동 (`vllm/vllm-openai:v0.17.0`, `Qwen/Qwen3-8B`, `:8100`)
- **Smoke Test API (`smoke/app/`)**
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r smoke/app/requirements.txt
  # 또는 오프라인 컨테이너 빌드
  cd smoke/app && docker build --build-arg APP_VERSION=0.1.1 -t slm-smoke-test-api:0.1.1 .
  ```
- **Kubernetes · KServe · Argo CD 플랫폼 (`platform/`, `cicd/`)**
  - 배포 전 `cicd/airgap/02_replacement_values.env.example` 및 `cicd/gitops/`의 플레이스홀더(`registry.example.invalid`)를 내부 Harbor 주소와 검증된 `sha256` Digest로 치환한 뒤 적용합니다.

---

## Quick Start

### 1. Smoke Test API 단위 테스트 및 사전 점검
```bash
PYTHONPATH=smoke/app python3 -m unittest discover -s smoke/app/tests -v
./cicd/runbooks/scripts/check_prerequisites.sh
```

### 2. 중앙 vLLM 서빙 허브 기동 및 검증 (`serving/`)
```bash
./serving/scripts/start.sh          # Qwen/Qwen3-8B 컨테이너 백그라운드 기동 (127.0.0.1:8100)
./serving/scripts/status.sh         # Compose 상태, /v1/models 응답, GPU 메모리 확인
python3 ./serving/scripts/test_chat.py
```

### 3. KServe 3종 모델 Smoke 실험 및 `/smoke-run-full` 실행
```bash
# KServe LLM / VLM / Embedding (각 2 Replica) 및 Smoke Pod 배포
kubectl apply -f platform/kserve/labs/three-model-smoke/namespaces.yaml
kubectl apply -f platform/kserve/labs/three-model-smoke/models.yaml
kubectl apply -f platform/kserve/labs/three-model-smoke/smoke.yaml

# Smoke API 상태 및 5-Probe 종합 검증
curl -s http://127.0.0.1:8080/health | jq
curl -s http://127.0.0.1:8080/smoke-run-full \
  -H 'Content-Type: application/json' \
  -d '{"vllm_base_url": "http://smoke-llm-predictor.slm-smoke-models.svc.cluster.local/v1", "model": "slm-smoke-llm"}' | jq
```

### 4. GitOps Kustomize 렌더링 및 변경 자동 검증 (`automation/`)
```bash
kustomize build cicd/gitops/overlays/airnd-dev
kustomize build cicd/gitops/overlays/airnd-prod
./automation/auto_sync_once.sh
```

---

## Project Structure

```text
llmservingops/
├── airgap/                         # 폐쇄망 반입 파일 목록(TSV), SHA-256 체크섬, 복원 Runbook
├── automation/                     # inotify 변경 감지 · 사전 검증(Secret/크기/테스트/Kustomize) · systemd 유저 서비스
├── cicd/
│   ├── airgap/                     # 폐쇄망 내부 자산 치환 가이드 및 non-root base Dockerfile
│   ├── argocd/                     # AppProject, DEV(자동 Sync) / PROD(수동 Sync) Application
│   ├── gitops/                     # Kustomize base & overlays (airnd-dev, airnd-prod)
│   ├── jenkins/                    # JCasC(casc.yaml), Jenkins Dockerfile, plugins.txt
│   ├── platform/                   # Namespace, RBAC, NetworkPolicy(default-deny / ingress / egress)
│   ├── runbooks/                   # 초기 구축 · DEV→PROD 승격 · 롤백 · 트러블슈팅 Runbook 및 점검 스크립트
│   └── security/                   # 변경 승인서 템플릿, 이미지/네트워크/RBAC 매트릭스, 보안 점검표
├── docs/
│   ├── architecture/               # 요청/배포/Smoke 경로 문서, 보고서, 다이어그램(PNG/SVG)
│   ├── current-state/              # 클러스터 실측 상태 스냅샷 (2026-08-07)
│   ├── decisions/                  # 모델 카탈로그(YAML) 및 플랫폼 아키텍처 결정 기록
│   └── history/                    # LiteLLM 설치 · Fallback 실험 · 프로젝트 변천 이력
├── evidence/selector-persistence/  # Kubernetes Service Selector / EndpointSlice 검증 시나리오 및 증적
├── livewiki/                       # 아키텍처 개요, 클래스/모듈 다이어그램(Mermaid), 빠른 시작 문서
├── platform/
│   ├── gpu-platform/               # Rocky Linux 9.8 GPU Operator v26.3.3 재패키징 Dockerfile · 매니페스트 · Trivy 리포트
│   ├── kserve/                     # KServe v0.19.0 설치 프로파일, lifecycle/three-model smoke, fallback 기준 구성
│   └── litellm/                    # LiteLLM Proxy config.yaml(120B→20B fallback), Kustomize 배포 선언
├── security/                       # Trivy 취약점 스캔, ModelScan 판정 CSV/MD, CycloneDX SBOM 요약
├── serving/                        # 중앙 vLLM 서빙 허브(docker-compose.yml, start/status/stop/test_chat.py)
├── smoke/app/                      # FastAPI Smoke Test API 0.1.1 (/health, /smoke-run-full), Jenkinsfile, 단위 테스트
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

현재 이 저장소에는 별도의 `LICENSE` 파일이 포함되어 있지 않습니다. 저장소 반입 가능 항목과 민감 정보·바이너리 제외 원칙은 [SECURITY.md](./SECURITY.md)를 따릅니다.
