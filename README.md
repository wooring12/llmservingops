# LLM ServingOps

LiteLLM, KServe, Rocky Linux 기반 vLLM 런타임과 폐쇄망 CI/CD 운영 구성을 재현하기 위한 Private 저장소입니다. 소스만 보관하는 애플리케이션 저장소가 아니라, 모델 서비스의 요청 경로와 플랫폼 선언, 이미지 제작 근거, 배포 절차, 보안 검증 이력을 함께 관리합니다.

## 전체 구조

```text
온라인 요청
외부 Client → L4/Ingress/Gateway → LiteLLM → KServe Predictor Service → Rocky vLLM Pod → Model

배포 제어
Git → Jenkins → Harbor → GitOps → Argo CD → KServe/Kubernetes

내부 점검
Smoke Client → KServe Predictor Service → Rocky vLLM Pod
```

KServe Controller는 온라인 요청을 직접 중계하지 않습니다. `InferenceService` 선언을 보고 Predictor Deployment, Service, Pod를 생성하고 원하는 상태로 유지하는 Control Plane입니다. 실제 요청은 Kubernetes Service가 Ready Predictor Pod로 전달합니다.

자세한 설명은 [아키텍처 안내](docs/architecture/README.md)와 [2026-08-07 실행 상태](docs/current-state/2026-08-07.md)를 먼저 확인합니다.

## 저장소 구성

| 경로 | 내용 |
|---|---|
| `docs/` | 아키텍처, 결정사항, 현재 상태, 추진·실험 이력 |
| `platform/litellm/` | 논리 Model ID와 fallback 라우팅 예제 |
| `platform/kserve/` | KServe 설치 설정, InferenceService, 실험 구성 |
| `platform/gpu-platform/` | Rocky 9.8 GPU 구성요소 이미지 제작·검증 근거 |
| `smoke/app/` | `/health`, `/smoke-run-full` Smoke Test API 0.1.1 |
| `cicd/` | Jenkins, GitOps, Argo CD, 배포·롤백 Runbook |
| `airgap/` | 폐쇄망 반입 목록, 체크섬, 복원 절차 |
| `security/` | SBOM, Trivy, ModelScan 정제 결과 |
| `evidence/` | 재현 가능한 네트워크·Selector 검증 시나리오 |

## 현재와 이력의 구분

- `docs/current-state/`: 조회 시점에 실제 클러스터에서 확인한 상태입니다.
- `platform/kserve/labs/three-model-smoke/`: 현재 실행 중인 LLM·VLM·Embedding 실험 구성입니다.
- `platform/litellm/fallback-reference/`와 `platform/kserve/reference-fallback/`: 120B→20B 강제 fallback 실험을 재현하기 위한 기준 구성입니다. 현재 백엔드 InferenceService가 없으므로 그대로는 end-to-end 동작하지 않습니다.
- `docs/history/`, `platform/**/reports/`, `airgap/`: 당시 실행 환경과 판단 근거를 보존한 이력입니다. 절대경로와 과거 버전 표기는 현재 적용값이 아닐 수 있습니다.

## 보관하지 않는 항목

모델 가중치, 컨테이너 이미지 TAR, 실제 Secret, Registry/GitLab 데이터, 캐시와 원시 운영 로그는 Git에 넣지 않습니다. 대용량 바이너리는 Harbor 또는 승인된 아티팩트 저장소에서 Digest와 SHA-256으로 식별하고, 이 저장소에는 목록과 검증 근거만 남깁니다.

보안 기준은 [SECURITY.md](SECURITY.md)를 따릅니다.
