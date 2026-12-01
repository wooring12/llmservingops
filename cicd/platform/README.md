# 플랫폼 리소스 적용 주의사항

1. Namespace와 RBAC는 플랫폼 승인 후 적용함.
2. Pod Security 버전 `latest`는 운영 적용 전에 실제 Kubernetes minor 버전으로 고정함.
3. Default Deny는 CNI와 허용 정책을 먼저 검증한 후 적용함.
4. `allow-vllm-egress.yaml`은 실제 vLLM Namespace와 Pod에 필요한 label을 붙인 후 적용함.
5. 외부 L4, Gateway, NodePort 접근은 별도 인바운드 정책과 실제 Source IP를 기준으로 설계함.
6. `imagePullSecret` 값은 Git에 저장하지 않음.
7. ResourceQuota 수치는 플랫폼 승인 전 예시 파일로만 사용함.
