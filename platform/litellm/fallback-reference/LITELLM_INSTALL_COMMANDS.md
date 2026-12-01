# LiteLLM 설치 명령

이 문서의 명령은 사용자가 직접 실행한다. 기존 vLLM 120B에는 변경을 가하지 않는다.

## 0. 전제 확인

Docker 업데이트가 끝난 뒤 서버 버전이 27.5.1인지 확인한다.

```bash
docker version --format 'Client={{.Client.Version}} Server={{.Server.Version}}'
```

## 1. LiteLLM 이미지 다운로드 및 Harbor 업로드

```bash
LITELLM_SOURCE='ghcr.io/berriai/litellm@sha256:af806882b7a6ced41658db5b6a7e98ed7b9b51d03b935e0417bf1c8552d688af'
LITELLM_TARGET='127.0.0.1:18091/slm/litellm:main-stable-20260803'

docker pull --platform linux/amd64 "$LITELLM_SOURCE"
docker tag "$LITELLM_SOURCE" "$LITELLM_TARGET"
docker push "$LITELLM_TARGET"
docker image inspect "$LITELLM_TARGET" --format 'IMAGE={{index .RepoTags 0}} ID={{.Id}}'
```

`docker push`가 인증 오류를 내는 경우에만 아래 명령을 실행한 뒤 다시 push한다.

```bash
docker login 127.0.0.1:18091
```

## 2. Namespace와 Secret 생성

```bash
kubectl apply -f platform/litellm/fallback-reference/namespace.yaml

LITELLM_MASTER_KEY="sk-$(openssl rand -hex 32)"

kubectl -n slm-gateway create secret generic litellm-secrets \
  --from-literal=LITELLM_MASTER_KEY="$LITELLM_MASTER_KEY" \
  --from-literal=VLLM_API_KEY='none' \
  --from-literal=VLLM_REASONING_API_BASE='http://vllm-gpt-oss-120b-svc.slm-gpu.svc.cluster.local:8011/v1' \
  --dry-run=client -o yaml | kubectl apply -f -
```

Secret 값을 화면이나 파일에 출력하지 않는다. 테스트가 끝날 때까지 현재 터미널의 `LITELLM_MASTER_KEY` 변수는 유지한다.

비공개 Harbor 이미지를 받기 위한 Namespace 전용 pull Secret을 생성한다. 기존 Docker 설정에서 `127.0.0.1:18091` 인증만 추출한다.

```bash
umask 077
HARBOR_SECRET_FILE="$(mktemp)"

export DOCKER_AUTH_FILE="${DOCKER_CONFIG:-${HOME}/.docker}/config.json"
python3 -c 'import json, os; server="127.0.0.1:18091"; d=json.load(open(os.environ["DOCKER_AUTH_FILE"])); print(json.dumps({"auths": {server: d["auths"][server]}}))' > "$HARBOR_SECRET_FILE"

kubectl -n slm-gateway create secret generic harbor-registry \
  --type=kubernetes.io/dockerconfigjson \
  --from-file=.dockerconfigjson="$HARBOR_SECRET_FILE" \
  --dry-run=client -o yaml | kubectl apply -f -

rm -f "$HARBOR_SECRET_FILE"
unset HARBOR_SECRET_FILE DOCKER_AUTH_FILE
```

## 3. LiteLLM 설치

적용 전에 한 번 더 렌더링과 구문을 검사한다.

```bash
kubectl kustomize platform/litellm/fallback-reference \
  | kubectl apply --dry-run=client -f -
```

실제 적용한다.

```bash
kubectl apply -k platform/litellm/fallback-reference
kubectl -n slm-gateway rollout status deployment/litellm-proxy --timeout=5m
kubectl -n slm-gateway get pod,service -o wide
```

Pod가 Ready가 되지 않으면 다음 두 명령의 결과를 확인하고 추가 변경을 중지한다.

```bash
kubectl -n slm-gateway describe pod -l app.kubernetes.io/name=litellm-proxy
kubectl -n slm-gateway logs deployment/litellm-proxy --tail=200
```

## 4. 포트 포워딩

```bash
kubectl -n slm-gateway port-forward service/litellm-proxy 4000:4000 \
  >/tmp/litellm-port-forward.log 2>&1 &
LITELLM_PORT_FORWARD_PID=$!
```

## 5. API 검증

```bash
curl -fsS http://127.0.0.1:4000/health/liveliness
```

```bash
curl -fsS http://127.0.0.1:4000/v1/models \
  -H "Authorization: Bearer ${LITELLM_MASTER_KEY}"
```

```bash
curl -fsS --max-time 900 http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer ${LITELLM_MASTER_KEY}" \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "helpnow-reasoning-v1",
    "messages": [
      {"role": "user", "content": "정상 연결 여부를 한국어 한 문장으로 답하세요."}
    ],
    "max_tokens": 64
  }'
```

## 6. 포트 포워딩과 셸 변수 정리

API 검증이 끝난 뒤 실행한다.

```bash
kill "$LITELLM_PORT_FORWARD_PID"
unset LITELLM_PORT_FORWARD_PID LITELLM_MASTER_KEY LITELLM_SOURCE LITELLM_TARGET
```

이 단계까지는 LiteLLM Service가 `ClusterIP`이므로 클러스터 내부에서만 호출할 수 있다. HelpNow 연결용 외부 엔드포인트는 실제 접근 위치를 확인한 뒤 별도로 결정한다.
