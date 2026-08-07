# 디렉터리 변경 자동 Push

`/data4/work/llmservingops`의 허용된 경로가 바뀌면 하위 디렉터리까지 감지하고, 30초 동안 변경을 모은 뒤 검증·커밋·Push합니다.

## 동작 순서

```text
inotify 변경 감지
  → 30초 debounce
  → 허용 경로 확인
  → Credential·50 MiB 초과 파일 검사
  → Shell·Python·Smoke 단위 테스트
  → Kustomize 렌더링과 Kubernetes client dry-run
  → Markdown 상대 링크 검사
  → 자동 커밋
  → 현재 자동화 브랜치 Push
```

검증이 실패하거나 사용자가 이미 Stage한 파일, merge/rebase 진행 상태, 원격에만 존재하는 새 커밋이 확인되면 자동 커밋과 Push를 중단합니다. 자동 pull, merge, rebase와 `main` 직접 Push는 수행하지 않습니다.

## 자동 반입 경로

```text
.gitignore
README.md
SECURITY.md
docs/
platform/
smoke/
cicd/
airgap/
security/
evidence/
automation/
```

모델, 이미지 TAR, 결과 파일과 캐시는 기존 `.gitignore` 기준으로 제외됩니다. 허용 목록 밖에 새 루트 경로가 생기면 운영자가 검토할 때까지 자동 Push하지 않습니다.

## 설치

현재 Checkout 브랜치를 감시 대상으로 설치합니다.

```bash
cd /data4/work/llmservingops
./automation/install_user_service.sh
```

설치 후 상태와 로그를 확인합니다.

```bash
systemctl --user status llmservingops-auto-sync.service
journalctl --user -u llmservingops-auto-sync.service -f
```

1회 검증·동기화만 직접 실행할 수도 있습니다.

```bash
./automation/auto_sync_once.sh
```

## 브랜치 변경

현재는 열려 있는 Draft PR을 갱신하기 위해 `agent/import-servingops`를 사용합니다. PR 병합 후 고정 자동화 브랜치로 전환할 때 다음 순서로 변경합니다.

```bash
git switch -c automation/servingops-sync main
git push -u origin automation/servingops-sync

SYNC_BRANCH=automation/servingops-sync \
  ./automation/install_user_service.sh
```

자동화 브랜치에서 `main`으로 보내는 Draft PR은 최초 한 번 별도로 생성합니다.

## 재부팅 이후 자동 시작

사용자 서비스는 사용자 systemd 세션과 함께 시작합니다. 로그아웃 상태에서도 부팅 직후 시작해야 한다면 관리자가 한 번 실행해야 합니다.

```bash
sudo loginctl enable-linger a202520153
```
