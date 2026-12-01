# SmokeTest API 0.3 pip 제거 검증

- 생성시각: 2026-07-21 13:27:15 KST +0900
- 이미지: `slm-smoke-test-api:0.3-vllm-dynamic-pip-removed`
- OS: Rocky Linux 9.8
- Python: 3.12.12
- `pip`, `pip3`, `uv`, `wheel` 실행 명령 없음
- `python -m pip` 비활성화됨
- `curl`은 `/usr/bin/curl`로 존재함. kubectl exec 기반 호출 가능
- Trivy 취약점 결과: CRITICAL 0, HIGH 0, MEDIUM 0, LOW 0

비고: Rocky dnf/yum 보호 의존성 때문에 `python3-pip` RPM 메타데이터는 남을 수 있으나 실행 가능한 pip 명령과 pip module은 제거됨.
