# 보안 인수 체크리스트

- [ ] Namespace 이름과 소유자 label 확인
- [ ] Pod Security Baseline enforce 확인
- [ ] Restricted audit/warn 결과 확인
- [ ] 일반 사용자의 Secret 접근 차단 확인
- [ ] PROD 직접 Deployment 변경 권한 차단 확인
- [ ] Default Deny와 필수 허용 통신 검증
- [ ] 외부 Registry 이미지 차단 정책 확인
- [ ] Harbor Digest 배포 확인
- [ ] CycloneDX SBOM과 Trivy JSON 확인
- [ ] Critical/High 예외 승인과 만료일 확인
- [ ] Jenkins Credential이 로그와 Git에 노출되지 않음
- [ ] Argo CD Repository Credential이 Git에 없음
- [ ] Argo CD AppProject 범위 제한 확인
- [ ] DEV 자동 Sync와 PROD 수동 Sync 구분 확인
- [ ] Namespace 앱 로그 중앙 검색 확인
- [ ] 생성ㆍ변경ㆍ삭제ㆍexec 감사로그 확인
- [ ] 이전 Digest 롤백 테스트 확인
- [ ] 노드 방화벽ㆍSELinuxㆍ인증서 증적 연결
