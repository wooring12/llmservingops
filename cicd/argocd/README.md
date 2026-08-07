# Argo CD 적용 기준

- `AppProject`는 AIRND가 사용할 Git 저장소, Namespace, 리소스 종류를 제한함.
- DEV Application은 자동 Sync, prune, selfHeal을 사용함.
- PROD Application은 자동 Sync를 사용하지 않고 승인 후 수동 Sync함.
- Namespace는 Argo CD가 만들지 않으며 플랫폼 승인 후 먼저 생성함.
- GitLab Repository Credential은 Argo CD Secret 또는 플랫폼 Credential 기능으로 등록함.
- Repository Token과 Harbor 비밀번호는 이 디렉터리에 기록하지 않음.

적용 전 다음 값을 실제 주소로 바꿔야 함.

```text
https://gitlab.internal/airnd/airnd-gitops.git
```
