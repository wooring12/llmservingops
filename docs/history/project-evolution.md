# 프로젝트 추진 배경ㆍ검증 이력ㆍ운영 노하우

## 문서 목적

본 문서는 폐쇄망 SLM 서빙 준비가 단순한 이미지 TAR 반입에서 GitLabㆍJenkinsㆍHarborㆍArgo CD 기반 배포체계로 발전한 이유와 그 과정에서 검증한 사실, 시행착오, 운영 판단 기준을 인수인계하기 위한 산출물임.

문서의 핵심 목적은 다음과 같음.

1. 현재 디렉터리가 왜 만들어졌는지 설명함.
2. 이미 검증된 범위와 실제 폐쇄망에서 추가 검증할 범위를 구분함.
3. 같은 장애와 설계 혼선을 반복하지 않도록 기술 판단의 근거를 남김.
4. 소스 변경부터 운영 배포ㆍ롤백까지 산출물 추적 기준을 제시함.

## 출발점

초기 목표는 외부망에서 준비한 모델과 컨테이너 이미지를 폐쇄망 GPU 서버로 반입해 vLLM으로 서빙하는 것이었음.

초기 반입 단위는 다음과 같았음.

```text
NVIDIA Driver
NVIDIA Container Toolkit
vLLM 이미지 TAR
SmokeTest 이미지 TAR
모델 가중치
SHA256
SBOM
Trivy 및 ModelScan 결과
Kubernetes YAML
```

이 방식은 최초 반입과 단발성 검증에는 적합하지만, 애플리케이션 코드가 변경될 때마다 외부에서 완성 이미지 TAR을 다시 만들어 반입하면 다음 문제가 발생함.

- 어떤 소스 commit으로 이미지를 만들었는지 추적하기 어려움
- 이미지 변경과 Kubernetes YAML 변경의 승인 이력이 분리됨
- DEV에서 검증한 이미지와 PROD에 배포한 이미지의 동일성 보장이 어려움
- 장애 발생 시 어떤 Digest로 롤백해야 하는지 명확하지 않음
- 수작업 명령에 의존해 재현성과 감사 대응력이 낮아짐

따라서 TAR은 최초 반입과 비상 복구용 운반 파일로 유지하되, 일상 변경은 내부 GitLab 소스를 기준으로 Jenkins가 이미지를 만들고 Harbor와 Argo CD로 배포하는 구조로 전환함.

## 발전 과정

### 1단계: 컨테이너와 모델 직접 반입

외부에서 이미지 TAR과 모델 파일을 준비하고 SHA256을 생성한 뒤 외장 저장장치로 반입하는 절차를 정리함.

이 단계에서 확립한 원칙:

- TAR은 이미지 객체 자체가 아니라 Docker/OCI 이미지 객체를 운반하는 아카이브임.
- 폐쇄망에서는 TAR을 `docker load` 또는 containerd import한 뒤 내부 Harbor 주소로 재태깅함.
- 모델 가중치는 이미지에 포함하지 않고 GPU 노드의 모델 저장경로에 배치한 뒤 `hostPath` 등으로 마운트함.
- 반입 전후 같은 파일에 대해 SHA256을 비교해 전송 무결성을 확인함.

### 2단계: Kubernetes 모델 서빙 구조 검증

`slm-dev`의 SmokeTest Pod와 `slm-gpu`의 vLLM Pod를 Service DNS로 연결하는 구조를 검증함.

```text
SmokeTest Pod
  -> vLLM ClusterIP Service DNS
  -> Ready vLLM Pod:8000
  -> 모델 응답
```

이 단계에서 확립한 원칙:

- Namespace 분리는 노드 분리와 다름.
- Kubernetes Service는 Pod 이름이 아니라 label selector와 Ready EndpointSlice를 통해 Pod를 찾음.
- Service `port`는 호출자가 보는 포트이고 `targetPort`는 컨테이너가 실제 수신하는 포트임.
- `--served-model-name`은 vLLM API의 모델 이름이며 Kubernetes Service 라우팅 대상을 바꾸지 않음.
- 모델 전환은 새 Pod가 Ready가 된 뒤 Service selector를 전환하고 EndpointSlice와 `/v1/models`를 재확인해야 함.

### 3단계: Rocky 기반 GPU Platform 검증

Host NVIDIA Driver를 사용하고 GPU Operator의 필수 컴포넌트를 Rocky Linux 9.8 기반으로 재패키징해 GPU 자원 노출과 실제 vLLM 서빙을 검증함.

검증한 핵심 결과:

```text
nvidia.com/gpu Capacity: 4
nvidia.com/gpu Allocatable: 4
GPU 요청 Pod 내부 nvidia-smi 성공
KURE-v1 vLLM embeddings 응답 성공
```

최종 성공 구성:

- Host NVIDIA Driver 사용
- Rocky GPU Operator/Validator 사용
- Rocky Container Toolkit 사용
- Rocky Device Plugin/GFD 사용
- Rocky NFD 사용
- Rocky MIG Manager 사용
- DCGM Exporter 비활성화

이 단계에서 확립한 원칙:

- Host에서 `nvidia-smi`가 성공해도 Kubernetes GPU 할당 성공을 의미하지 않음.
- Node의 `nvidia.com/gpu` Capacity/Allocatable과 실제 GPU 요청 Pod 내부 실행까지 확인해야 함.
- Docker와 k3s containerd는 서로 다른 이미지 저장소와 런타임임.
- 로컬 Harbor가 Docker로 실행 중이더라도 k3s Pod 실행은 containerd 상태와 구분해서 판단해야 함.
- Operator 이미지 하나만으로 전체 GPU 기능이 완성되지 않으며 Toolkit, Device Plugin, NFD 등의 하위 컴포넌트가 함께 필요함.

### 4단계: SmokeTest API 기능 확장

SmokeTest API가 고정된 단일 vLLM 주소만 호출하는 구조에서, 요청 시 Service DNSㆍ포트ㆍ모델ㆍAPI 기능을 지정할 수 있는 동적 테스트 구조로 확장됨.

검증 목적:

- `/health`로 SmokeTest 자체 상태 확인
- `/capabilities`로 지원 기능 확인
- `/vllm/models`로 실제 vLLM 모델 등록 확인
- Chat, Embeddings, Pooling, Multimodal 등 모델 유형별 API 응답 확인
- 요청과 응답 JSON을 증적으로 저장

이 단계에서 확립한 원칙:

- SmokeTest `/health` 성공은 SmokeTest 컨테이너만 정상이라는 의미임.
- 실제 모델 성공 판정에는 vLLM Service DNS 연결, `/v1/models`, 모델별 기능 응답이 모두 필요함.
- 생성 모델과 임베딩 모델은 엔드포인트와 결과 판정 기준이 다름.
- 긴 컨텍스트 테스트는 입력 토큰과 출력 예약 토큰의 합이 모델 최대 컨텍스트를 넘지 않아야 함.

### 5단계: GitLabㆍJenkinsㆍHarborㆍArgo CD 실험

단일 서버 실험환경에서 애플리케이션 소스를 변경한 뒤 다음 흐름을 실제로 수행함.

```text
소스 변경 및 Git commit
  -> Jenkins Checkout
  -> 단위 테스트
  -> 컨테이너 Build 및 Health 테스트
  -> Harbor Push
  -> 이미지 Digest 확정
  -> GitOps 이미지 Digest 변경
  -> Argo CD 동기화
  -> Kubernetes Deployment 갱신
  -> HealthㆍvLLM modelsㆍChat 응답 확인
```

확인 결과:

- Jenkins Build 성공
- 단위 테스트 2건 성공
- Harbor Digest 생성 확인
- Argo CD `Synced`, `Healthy` 확인
- 배포된 `/health`에서 소스 revision 확인
- vLLM models와 Chat API HTTP 200 확인

참조 증적은 `08_evidence/reference_lab/`에 보관함.

### 6단계: 실제 폐쇄망 적용 템플릿 구성

실험 결과를 바탕으로 `airnd-dev`, `airnd-prod`를 위한 앱 저장소와 GitOps 저장소 구조를 분리하고 다음 정책을 템플릿화함.

- DEV Argo CD 자동 Sync
- PROD Argo CD 수동 승인 Sync
- DEV 검증 이미지를 재빌드하지 않고 동일 Digest로 PROD 승격
- Git revert 기반 롤백
- Namespace RBAC, NetworkPolicy, ResourceQuota
- Harbor 전용 이미지 정책
- Trivy, CycloneDX SBOM, 보안 예외 양식
- 폐쇄망 도구와 기반 이미지 준비 목록

### 7단계: 기존 최종 이미지 통합

기존 최종 반입 이미지와 Rocky GPU Platform 성공 이미지를 현재 프로젝트에 독립 복사함.

```text
Runtime 이미지 2개
GPU Platform 이미지 5개
총 7개, 약 15.94 GiB
```

통합 경로:

```text
09_container_images/
```

검증 결과:

- SHA256 7/7 성공
- Docker archive `manifest.json` 7/7 확인
- GPU Operator Helm chart SHA256 성공

## 핵심 설계 판단

| 주제 | 최종 판단 | 이유 |
|---|---|---|
| 소스와 배포 정의 | 앱 저장소와 GitOps 저장소 분리 | 소스 변경과 운영 배포 승인 경계를 분리하기 위함 |
| 이미지 식별 | tag가 아닌 Digest 배포 | 변경 불가능한 실제 이미지 객체를 고정하기 위함 |
| DEV 배포 | 자동 Sync | 반복 검증 속도와 상태 복구 자동화 목적 |
| PROD 배포 | 수동 Sync | 운영 승인과 작업 시점을 통제하기 위함 |
| PROD 승격 | DEV와 동일 Digest 복제 | 재빌드로 인한 내용 변경 방지 |
| 롤백 | 이전 GitOps commit revert | 배포 상태와 감사 이력을 동시에 복구하기 위함 |
| 모델 파일 | GPU 노드 저장소와 volume mount | 대용량 가중치를 앱 이미지와 분리하기 위함 |
| Driver | Host OS 설치본 사용 | Kernel 결합성과 운영 표준화를 고려함 |
| 이미지 반입 | TAR은 최초 등록ㆍ복구 수단 | 일상 변경은 내부 CI/CD에서 생성하는 것이 추적에 유리함 |
| 증적 | commitㆍbuildㆍSBOMㆍDigestㆍGitOps commit 연계 | 변경부터 배포까지 단일 추적키를 만들기 위함 |

## 시행착오와 교훈

| 문제 | 원인 | 조치 및 교훈 |
|---|---|---|
| Jenkins 옵션 오류 | 설치되지 않은 Pipeline plugin 옵션 사용 | 사내 Jenkins plugin baseline을 먼저 확인해야 함 |
| Jenkins 컨테이너에서 Build mount 실패 | Host Docker와 Jenkins 컨테이너 workspace 경로 차이 | Jenkins Agent 실행방식과 volume 경계를 명확히 해야 함 |
| Health 검증 실패 | JSON 값을 문자열 검색으로 잘못 판정 | 구조화된 JSON 파싱으로 commit 값을 검증해야 함 |
| Chat 응답 content가 비어 있음 | Reasoning이 작은 출력 토큰 한도를 소진 | 모델별 최소 출력 예산을 테스트 기준에 포함해야 함 |
| Non-root Python 실행 실패 | `/opt/venv/bin/python`이 `/root/.local`을 참조 | runtime을 `/opt` 아래 독립 배치하고 UID 10001로 검증해야 함 |
| GPU Operator Validator 실패 | 재패키징 이미지에 `/opt/validator/manifests` 누락 | 바이너리뿐 아니라 실행 시 참조하는 리소스까지 비교해야 함 |
| GPU Pod runtime hook 실패 | Host Toolkit과 Operator 기대 버전 불일치 | DriverㆍToolkitㆍOperatorㆍKubernetes의 버전 정합성을 함께 검증해야 함 |
| Harbor 중단과 GPU Pod 상태 혼동 | Harbor는 Docker, k3s는 containerd 사용 | Registry 장애와 Kubernetes 런타임 장애를 분리 진단해야 함 |
| Service 전환 혼선 | API 모델명과 Kubernetes selector를 같은 개념으로 봄 | Service selector, EndpointSlice, vLLM 모델명을 각각 확인해야 함 |

## 검증된 범위와 미검증 범위

### 현재 검증된 내용

- 단일 물리 서버 실험환경의 GitLabㆍJenkinsㆍHarborㆍArgo CD 배포 흐름
- Rocky 기반 앱 이미지의 non-rootㆍread-only root filesystem 실행
- vLLMㆍSmokeTestㆍGPU Platform 이미지 TAR 7개 무결성
- Kubernetes Service DNS 기반 SmokeTest와 vLLM 통신
- GPU Operator 기반 GPU Capacity/Allocatable 노출
- GPU 요청 Pod 및 KURE-v1 vLLM API 응답

### 실제 사내 폐쇄망에서 추가 검증할 내용

- 실제 GitLab Webhook 또는 사내 표준 수동 Pipeline 호출
- Jenkins Agent의 Docker/Buildah/Kaniko 등 실제 Build 실행방식
- 사내 Harbor TLS, CA, Robot Account, 불변 tag 정책
- Argo CD Repository Credential과 대상 Namespace 권한
- 실제 devㆍGPU 물리 노드 간 Service DNS와 NetworkPolicy
- Rocky Linux 9.8 Host와 사내 NVIDIA Driver/Operator 버전 정합성
- Trivy Offline DB 갱신과 취약점 차단 기준
- 중앙 로그와 Kubernetes Audit 연계
- PROD 승인, 안정화 기간, 롤백 훈련
- Rocky GPU 부속 재패키징 이미지 4개의 개별 SBOM/Trivy 재수행

## 운영 인수인계 순서

1. `00_overview/03_prerequisites_checklist.md`로 사내 플랫폼 조건을 확인함.
2. `05_airgap/01_import_and_internal_assets.md`로 반입 대상과 기존 제공 대상을 구분함.
3. `09_container_images/verify_images.sh`로 기존 이미지 무결성을 확인함.
4. 앱 소스와 GitOps 템플릿의 예시 주소를 사내 값으로 교체함.
5. Jenkins Credentials, Harbor Robot Account, Argo CD Repository Credential을 플랫폼 절차로 등록함.
6. DEV Pipeline을 실행하고 commitㆍBuild 번호ㆍSBOMㆍTrivyㆍDigest를 보관함.
7. Argo CD DEV `Synced/Healthy`, Ready EndpointSlice, Smoke 응답을 확인함.
8. 운영 승인 후 DEV와 동일 Digest를 PROD Repository로 승격함.
9. PROD GitOps MR 승인 후 Argo CD 수동 Sync를 수행함.
10. 안정화 확인 또는 `06_runbooks/03_rollback.md`에 따라 이전 Digest로 복구함.

## 성공 판정 기준

다음 항목이 하나의 변경 건으로 연결되어야 완료로 판정함.

```text
변경 요청
  = Git commit
  = Jenkins Build
  = 테스트 결과
  = SBOM/Trivy 결과
  = Harbor Digest
  = GitOps commit
  = Argo CD Sync/Health
  = 배포 Smoke 결과
  = 승인 또는 롤백 기록
```

Pod가 `Running`이거나 `/health`만 HTTP 200인 상태는 모델 서비스 전체 성공으로 판정하지 않음.

## 관련 산출물

| 산출물 | 경로 |
|---|---|
| 전체 아키텍처 | `00_overview/01_architecture.md` |
| 준비사항 | `00_overview/03_prerequisites_checklist.md` |
| 보안통제 | `00_overview/04_security_control_mapping.md` |
| 산출물 관리대장 | `00_overview/05_artifact_register.md` |
| 폐쇄망 반입 준비 | `05_airgap/01_import_and_internal_assets.md` |
| 최초 구축 런북 | `06_runbooks/01_initial_setup.md` |
| DEVㆍPROD 배포 | `06_runbooks/02_release_dev_to_prod.md` |
| 롤백 | `06_runbooks/03_rollback.md` |
| 기존 성공 실험 증적 | `08_evidence/reference_lab/` |
| 기존 최종 이미지 | `09_container_images/` |
