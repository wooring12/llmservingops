# 로그와 감사 요구사항

## 수집 대상을 분리함

| 로그 | 발생 위치 | 필수 내용 | 관리 주체 |
|---|---|---|---|
| 앱 로그 | AIRND Pod stdout/stderr | 시각, 요청 ID, 경로, 상태코드, 처리시간, 모델명 | AIRND |
| vLLM 로그 | GPU Namespace Pod | 요청 상태, 토큰, 지연, GPU/KV 상태 | GPU 운영 |
| Kubernetes 감사로그 | API Server | 사용자, 동작, Namespace, 객체, Source IP, 결과 | 플랫폼/보안 |
| Argo CD 로그 | controller/repo-server | Git revision, Sync, Health, 오류 | 플랫폼/AIRND |
| Jenkins 로그 | Pipeline Build | commit, test, scan, Digest, 결과 | CI 운영/AIRND |
| Harbor 감사로그 | Harbor | Push, Pull, 삭제, 사용자, Digest | Registry 운영 |

## AIRND Namespace 검색 조건

```text
kubernetes.namespace_name:"airnd-dev"
kubernetes.namespace_name:"airnd-prod"
```

실제 검색 필드명은 사내 Elasticsearch, Loki 또는 SIEM 스키마에 맞춰 확정함.

## 감사 확인 대상

- Deployment 생성ㆍ수정ㆍ삭제
- Pod 생성ㆍ삭제
- `kubectl exec`, attach, port-forward
- Secret 조회ㆍ수정 시도
- RoleㆍRoleBinding 변경
- NetworkPolicy 변경
- Argo CD Application Sync와 Rollback
- 비인가 요청과 거부 결과

## 인수 증적

1. DEV Pod 로그를 Namespace 조건으로 조회한 화면 또는 JSON
2. PROD Deployment 변경 감사로그
3. 일반 사용자의 Secret 조회 거부 감사로그
4. `kubectl exec` 사용자와 Source IP 기록
5. Argo CD Sync의 Git revision 기록
6. 보존기간과 열람권한 승인 문서

앱 로그는 Pod 내부 동작을 설명하고 Kubernetes 감사로그는 누가 API를 조작했는지 설명하므로 서로 대체할 수 없음.
