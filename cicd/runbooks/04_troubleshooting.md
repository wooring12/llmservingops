# 장애 확인 순서

## Jenkins 실패

```bash
rg -n 'ERROR|FAILED|Exception|denied|unauthorized' <jenkins-console-log>
```

첫 번째 실제 오류부터 확인함.

## Harbor Push 실패

```bash
curl -fsS https://harbor.internal/api/v2.0/health | jq
```

Harbor 서비스 상태를 확인함.

```bash
docker login harbor.internal
```

Robot Account, 인증서, Registry 접근을 확인함.

## Argo CD OutOfSync

```bash
kubectl get application airnd-dev -n argocd -o yaml | rg -n 'message:|reason:|status:|revision:'
```

Git 조회, 렌더링, 적용 오류를 확인함.

```bash
kubectl logs -n argocd deployment/argocd-repo-server --tail=200
```

GitOps 저장소 접근과 Kustomize 오류를 확인함.

```bash
kubectl logs -n argocd statefulset/argocd-application-controller --tail=200
```

Kubernetes 적용과 상태 비교 오류를 확인함.

## Pod Pending 또는 시작 실패

```bash
kubectl describe pod -n airnd-dev -l app.kubernetes.io/name=slm-smoke-test-api
```

스케줄링, ImagePull, Pod Security, Secret 오류를 확인함.

```bash
kubectl get events -n airnd-dev --sort-by=.lastTimestamp | tail -50
```

최근 Namespace 이벤트를 시간순으로 확인함.

## Pod Running이지만 Service 실패

```bash
kubectl get endpointslice -n airnd-dev -l kubernetes.io/service-name=slm-smoke-test-api -o wide
```

Service가 Ready Pod IP와 포트를 가지고 있는지 확인함.

```bash
kubectl logs -n airnd-dev deployment/slm-smoke-test-api --tail=200
```

애플리케이션 시작과 요청 오류를 확인함.

## vLLM 연결 실패

```bash
kubectl exec -n airnd-dev deployment/slm-smoke-test-api -- python -c 'import os; print(os.environ["VLLM_BASE_URL"])'
```

Pod에 전달된 vLLM Service DNS를 확인함.

```bash
kubectl exec -n airnd-dev deployment/slm-smoke-test-api -- python -c 'import os,urllib.request; print(urllib.request.urlopen(os.environ["VLLM_BASE_URL"] + "/models", timeout=30).read().decode())'
```

Smoke Pod 내부에서 vLLM Service DNS와 API 응답을 직접 확인함.

## NetworkPolicy 의심

```bash
kubectl get networkpolicy -n airnd-dev -o yaml
```

Default Deny와 허용 selectorㆍport를 확인함.

```bash
kubectl get ns --show-labels
```

정책이 참조하는 Namespace label을 확인함.

```bash
kubectl get pod -A --show-labels | rg 'vllm|smoke'
```

정책이 참조하는 Pod label을 확인함.
