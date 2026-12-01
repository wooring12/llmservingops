# 최초 구축 절차

모든 명령은 실제 폐쇄망의 `kubectl` 가능 관리 노드에서 실행함.

## 1. 대상 클러스터 확인

```bash
kubectl config current-context
```

현재 명령이 적용될 Kubernetes 클러스터를 확인함.

```bash
kubectl get nodes -o wide
```

DEV/GPU 노드와 상태를 확인함.

```bash
kubectl version
```

Pod Security 버전에 기록할 Kubernetes minor 버전을 확인함.

## 2. 미설정 값 검색

```bash
rg -n 'gitlab\.internal|harbor\.internal|registry\.example\.invalid|replace-' .
```

사내 실제 값으로 바꿔야 할 위치를 전부 찾음.

## 3. YAML 구조 확인

```bash
kubectl apply --dry-run=client -f 03_platform/namespaces/airnd-dev.yaml
```

DEV Namespace YAML의 기본 문법을 확인함.

```bash
kubectl apply --dry-run=client -f 03_platform/namespaces/airnd-prod.yaml
```

PROD Namespace YAML의 기본 문법을 확인함.

```bash
kustomize build 02_gitops_repo/overlays/airnd-dev >/tmp/airnd-dev-rendered.yaml
```

DEV overlay를 최종 Kubernetes YAML로 렌더링함.

```bash
kustomize build 02_gitops_repo/overlays/airnd-prod >/tmp/airnd-prod-rendered.yaml
```

PROD overlay를 최종 Kubernetes YAML로 렌더링함.

## 4. Namespace 선생성

```bash
kubectl apply -f 03_platform/namespaces/airnd-dev.yaml
```

승인된 DEV Namespace와 Pod Security label을 생성함.

```bash
kubectl apply -f 03_platform/namespaces/airnd-prod.yaml
```

승인된 PROD Namespace와 Pod Security label을 생성함.

```bash
kubectl get ns airnd-dev airnd-prod --show-labels
```

환경ㆍ소유자ㆍPod Security label 적용 결과를 확인함.

## 5. Harbor Pull Secret 생성

```bash
docker login harbor.internal
```

관리 노드의 Docker 인증 파일에 Harbor 인증정보를 안전하게 등록함.

```bash
kubectl create secret generic airnd-harbor-pull -n airnd-dev --from-file=.dockerconfigjson="$HOME/.docker/config.json" --type=kubernetes.io/dockerconfigjson
```

DEV Pod가 Harbor 이미지를 Pull할 Secret을 생성함.

```bash
kubectl create secret generic airnd-harbor-pull -n airnd-prod --from-file=.dockerconfigjson="$HOME/.docker/config.json" --type=kubernetes.io/dockerconfigjson
```

PROD용 Pull Secret을 DEV와 별도로 생성함.

## 6. 조회 권한 적용

```bash
kubectl apply -f 03_platform/rbac/namespace-observer.yaml
```

DEV/PROD 사용자 그룹에 Secret을 제외한 조회 권한을 부여함.

```bash
kubectl auth can-i get pods -n airnd-prod --as-group=airnd-prod-viewers --as=test-user
```

운영 조회 그룹의 Pod 조회 권한을 확인함.

```bash
kubectl auth can-i get secrets -n airnd-prod --as-group=airnd-prod-viewers --as=test-user
```

운영 조회 그룹이 Secret을 읽을 수 없어야 함.

## 7. Argo CD 리소스 적용

```bash
kubectl apply --dry-run=client -f 04_argocd/appproject.yaml
```

AIRND AppProject YAML 문법을 확인함.

```bash
kubectl apply -f 04_argocd/appproject.yaml
```

허용 저장소ㆍNamespaceㆍ리소스를 제한하는 AppProject를 생성함.

```bash
kubectl apply -f 04_argocd/application-dev.yaml
```

DEV 자동 동기화 Application을 생성함.

```bash
kubectl apply -f 04_argocd/application-prod.yaml
```

PROD 수동 동기화 Application을 생성함.

```bash
kubectl get applications -n argocd
```

DEV/PROD Application의 Sync와 Health 상태를 확인함.

## 8. NetworkPolicy 적용 전 검증

```bash
kubectl get ns --show-labels
```

vLLM Namespace와 승인된 호출 Namespace에 필요한 label이 있는지 확인함.

```bash
kubectl get pod -A --show-labels | rg 'vllm|smoke'
```

NetworkPolicy selector가 실제 Pod label과 일치하는지 확인함.

Default Deny는 DNS와 vLLM 허용 정책을 실제 label에 맞게 수정하고 통신시험을 준비한 뒤 마지막에 적용함. 잘못된 selector로 먼저 적용하면 앱 통신이 모두 차단될 수 있음.

## 9. 최초 상태 수집

```bash
./06_runbooks/scripts/collect_evidence.sh
```

Namespace, Argo CD, Pod, Service, EndpointSlice, 이벤트를 신규 증적 디렉터리에 저장함.
