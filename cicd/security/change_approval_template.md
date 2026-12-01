# 운영 변경 승인서

| 항목 | 값 |
|---|---|
| 변경번호 | |
| 서비스명 | |
| 변경 목적 | |
| 영향 Namespace | `airnd-prod` |
| 소스 commit | |
| DEV GitOps commit | |
| DEV 이미지 Digest | |
| PROD Harbor 이미지 Digest | |
| PROD GitOps branch/commit | |
| SBOM 파일 | |
| Trivy 결과 | |
| DEV Smoke 결과 | |
| 변경 예정일시 | |
| 안정화 관찰시간 | |
| 이전 정상 Digest | |
| 롤백 조건 | |
| 개발 승인자 | |
| 운영 승인자 | |
| 정보보호 승인자 | |

## 승인 조건

- DEV와 PROD Harbor Artifact Digest가 같음.
- Critical/High 취약점이 정책을 통과하거나 승인된 예외가 있음.
- DEV 기능ㆍ보안ㆍ성능 Smoke가 성공함.
- 이전 정상 Digest와 롤백 절차가 준비됨.
- PROD GitOps 변경이 승인된 Digest 외 다른 설정을 포함하지 않음.
