# 폐쇄망 준비물

## 이미 플랫폼에 있으면 다시 반입하지 않는 항목

| 항목 | 형태 | 필요 조건 |
|---|---|---|
| GitLab | 플랫폼 서비스 | 앱ㆍGitOps 저장소와 Token 발급 가능 |
| Jenkins | 플랫폼 서비스 | 승인된 Agent와 Credentials 사용 가능 |
| Harbor | Registry 서비스 | 기반ㆍScannerㆍ앱 이미지 저장 가능 |
| Argo CD | Kubernetes Add-on | GitOps 저장소와 대상 Namespace 접근 가능 |
| Kubernetes | 플랫폼 | Namespace, PSA, RBAC, NetworkPolicy 지원 |
| 중앙 로그 | 플랫폼 | Namespace 기준 검색과 감사로그 조회 가능 |

## AIRND가 준비할 항목

| 항목 | 형태 | 용도 |
|---|---|---|
| Smoke Test API 소스 | GitLab Repository | 모델 기능 검증 앱 |
| Dockerfile | 소스 파일 | Rocky 기반 앱 이미지 생성 |
| Jenkinsfile | Pipeline 파일 | 빌드ㆍ테스트ㆍ검사ㆍPush 자동화 |
| GitOps YAML | GitLab Repository | DEV/PROD 배포 상태 정의 |
| Rocky Python 기반 이미지 | OCI 이미지 | 외부 다운로드 없는 앱 빌드 |
| Trivy 실행환경 | CLI 또는 OCI 이미지 | 이미지 취약점과 SBOM 산출 |
| Trivy Offline DB | 데이터 디렉터리/아카이브 | 폐쇄망 CVE 판정 데이터 |
| Kustomize | Jenkins Agent 실행파일 | GitOps 이미지 Digest 변경 |
| Skopeo | Jenkins Agent 실행파일 | DEV 이미지를 PROD Repository로 재빌드 없이 복제 |
| Harbor Robot Account | Credential | Jenkins Push와 Node Pull |
| GitLab Token | Credential | Jenkins GitOps 변경 |
| Argo CD Repository Credential | Secret | GitOps 저장소 조회 |

## 기반 이미지 필수 내용

```text
Rocky Linux 9.8
Python 3.12.12
FastAPI
Uvicorn
HTTPX
CA 인증서
실행 사용자 UID/GID 10001
pip 제거 또는 실행 불가 처리
```

기반 이미지는 외부 구간에서 패키지 설치와 검사를 마친 뒤 Harbor에 등록함. 내부 Jenkins는 이 이미지를 Pull하여 소스만 복사하므로 빌드 중 인터넷이 필요하지 않음.

기존 실험용 기반 이미지는 `/opt/venv/bin/python`이 `/root/.local/...`을 가리켜 non-root 실행이 불가능했음. `base_image/Dockerfile.repack-nonroot`는 이 Python runtime을 `/opt/python-runtime`으로 옮겨 기존 패키지를 유지하면서 non-root 실행이 가능하도록 재패키징하는 전환용 정의임.

신규 기반 이미지는 처음부터 Python runtime을 `/opt` 아래 설치하는 방식이 우선이며, 재패키징 이미지는 Trivy와 SBOM 검사를 다시 수행한 뒤 사용함.

## 조건부 반입 이미지

| 이미지 | 반입 조건 |
|---|---|
| GitLab 이미지 묶음 | 내부 GitLab이 없거나 신규 구축할 때만 필요 |
| Jenkins Controller/Agent | 내부 Jenkins 또는 필요한 Agent가 없을 때만 필요 |
| Harbor 이미지 묶음 | 내부 Harbor가 없을 때만 필요 |
| Argo CD 이미지 묶음과 manifest/chart | 내부 Argo CD가 없을 때만 필요 |
| Rocky Python 기반 이미지 | AIRND 요구 버전이 Harbor에 없으면 필수 |
| Trivy 이미지 | Jenkins Agent에 Trivy CLI가 없으면 필수 |

## 내부 등록 후 확인할 식별값

- Harbor Repository와 Project
- 이미지 tag
- 이미지 Digest
- 기반 OS와 Python 버전
- Trivy DB 생성일
- SBOM 생성 도구와 버전
- Jenkins Agent 도구 버전
- Skopeo 버전과 Digest 동일성 확인 결과
- Argo CD 버전
- Kubernetes 버전

## 이 프로젝트에 포함된 기존 최종 이미지

기존 최종 이미지 TAR 7개와 통합 SHA256은 `09_container_images/`에 복사함.

```text
Runtime 2개
  - Rocky 9.8 vLLM 0.23.0
  - Rocky 기반 SmokeTest API 0.3

GPU Platform 5개
  - GPU Operator/Validator
  - Container Toolkit
  - Device Plugin/GFD
  - Node Feature Discovery
  - MIG Manager
```

최종 성공 구성은 Host NVIDIA Driver를 사용하고 DCGM Exporter를 비활성화했으므로 해당 이미지 TAR은 이 세트에 포함하지 않음. GPU Operator Helm chart는 `05_airgap/gpu_operator_chart/`에 별도로 복사함.
