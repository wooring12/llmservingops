# Rocky Python 기반 이미지

## 권장안

신규 기반 이미지는 Python 3.12.12와 virtual environment를 `/opt` 아래 설치하고 UID/GID `10001`에서 다음 명령이 성공해야 함.

```bash
/opt/venv/bin/python -c 'import fastapi,httpx,uvicorn'
```

## 기존 이미지 전환안

기존 이미지의 `/opt/venv/bin/python`이 `/root/.local/...`을 가리키면 non-root Pod에서 실행되지 않음.

다음 명령으로 전환용 이미지를 만듦.

```bash
docker build --network=none --pull=false \
  -f Dockerfile.repack-nonroot \
  --build-arg SOURCE_IMAGE=<기존-Rocky-Python-이미지> \
  -t <Harbor>/base/airnd-rocky-python:9.8-3.12.12-nonroot .
```

외부 네트워크 없이 기존 Python runtime과 설치 패키지를 `/opt` 아래로 재배치함.

완료 후 다음 항목을 다시 수행해야 함.

1. non-root Python import 시험
2. CycloneDX SBOM 생성
3. Trivy 취약점 검사
4. Harbor Push와 Digest 확인
5. 앱 test/runtime target 빌드
6. Kubernetes Restricted audit 결과 확인
