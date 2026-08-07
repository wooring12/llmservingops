# 자동 동기화 설치 상태

- 설치 시각: 2026-08-07 13:45 KST
- 감시 경로: `/data4/work/llmservingops`
- 자동 Push 브랜치: `agent/import-servingops`
- 변경 수집 시간: 30초
- 사용자 서비스: `llmservingops-auto-sync.service`
- 사용자 로컬 감시 도구: `inotifywait 3.14`

이 문서는 서비스 기동 후 실제 파일 변경 트리거로 생성했습니다. 감시기가 이 변경을 발견하고 검증, 자동 커밋, 원격 Push까지 완료하는지 확인하는 설치 증적입니다.

현재 `loginctl`의 `Linger=no`이므로 로그인된 사용자 세션에서는 서비스가 자동 재시작되지만, 사용자가 로그인하지 않은 부팅 직후부터 실행하려면 관리자가 다음 설정을 한 번 적용해야 합니다.

```bash
sudo loginctl enable-linger a202520153
```
