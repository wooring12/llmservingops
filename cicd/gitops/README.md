# GitOps 저장소

이 디렉터리는 앱 소스 저장소와 분리된 GitLab GitOps 저장소로 사용함.

```text
base/
  공통 Deployment, Service, ServiceAccount
overlays/airnd-dev/
  DEV Namespace, DEV vLLM 주소, DEV 이미지 Digest
overlays/airnd-prod/
  PROD Namespace, PROD vLLM 주소, 승인된 운영 Digest
```

DEV Jenkins는 `overlays/airnd-dev/kustomization.yaml`의 Digest만 자동 변경함.

PROD는 DEV에서 검증한 이미지를 PROD Harbor Repository에 동일 Digest로 복제한 뒤 Merge Request로 `overlays/airnd-prod/kustomization.yaml`에 반영함. PROD 승격 과정에서 이미지를 다시 빌드하지 않음.

`registry.example.invalid`는 의도적인 미설정 값임. 최초 실행 전에 실제 Harbor 저장소와 Digest로 교체해야 함.
