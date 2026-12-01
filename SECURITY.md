# 보안 및 저장소 반입 기준

## Git에 포함하는 것

- Secret이 제거된 Kubernetes·Kustomize·Argo CD 선언
- Dockerfile, 빌드 스크립트, Smoke Test 소스
- 이미지 Digest와 파일 SHA-256
- 정제된 SBOM, Trivy, ModelScan 결과와 운영 Runbook

## Git에 포함하지 않는 것

- 실제 API Key, Password, Token, Docker config와 kubeconfig
- Kubernetes Secret 실값 파일
- 모델 가중치와 컨테이너 이미지 TAR
- Harbor·GitLab 데이터, 캐시, 원시 운영 로그
- 실행 결과에 포함된 사용자 Prompt 또는 민감 데이터

Secret은 CI/CD Credential Store, Kubernetes Secret 또는 승인된 외부 Secret 관리 체계에서 주입합니다. 예제 파일에는 가짜 값 또는 환경변수 이름만 둡니다.

커밋 전에는 비밀값 검색, 50 MiB 초과 파일 검색, YAML 렌더링, Shell 구문 검사와 Smoke App 테스트를 수행합니다.
