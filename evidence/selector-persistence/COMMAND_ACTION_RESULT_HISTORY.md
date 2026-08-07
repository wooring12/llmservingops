# Kubernetes Service Selector 실험 명령어·행위·결과 이력

## 1. 문서 목적

이 문서는 2026-08-03에 수행한 다음 세 가지 실험을 실제 실행 순서대로 기록한다.

1. 단독 Pod 삭제 후 수동 재생성
2. Deployment Pod 삭제 후 자동 재생성
3. 20B selector가 적힌 Service YAML 명시적 재적용

각 단계는 `명령어 → 행위 → 결과` 순서로 작성했다. 출력은 판정에 필요한 필드만 정리했으며 UID, IP, selector, Endpoint 및 모델 ID는 실제 실행값이다.

## 2. 실험 범위

- 실험 namespace: `vllm-selector-lab`
- 실서비스 namespace: `slm-gpu`
- 실험 Service: `vllm-selector-lab/vllm-model-switch-svc`
- 실서비스 Service: `slm-gpu/vllm-model-switch-svc`
- 컨테이너 이미지: `rocky98-vllm:0.23.0-py31212-pip-removed`
- imageID: `sha256:20db5e8d565abc887dcd617e908436644c29d0692be8bec3f1925fbc98cc7005`
- 주의: 실제 모델 가중치는 로딩하지 않고 동일 이미지에서 경량 `/v1/models` 응답기를 실행했다.

## 3. 실험 준비

### 3.1 Manifest 구문 검증

명령어:

```bash
kubectl apply --dry-run=client \
  -f /data4/vllm-selector-persistence-lab-20260803/00-namespace-service.yaml \
  -f /data4/vllm-selector-persistence-lab-20260803/01-standalone-pods.yaml \
  -f /data4/vllm-selector-persistence-lab-20260803/02-deployments.yaml
```

행위:

실제 클러스터를 변경하지 않고 Namespace, Service, 단독 Pod 및 Deployment manifest를 Kubernetes 클라이언트에서 검증했다.

결과:

```text
namespace/vllm-selector-lab created (dry run)
service/vllm-model-switch-svc created (dry run)
pod/vllm-gpt-oss-20b-standalone created (dry run)
pod/vllm-gpt-oss-120b-standalone created (dry run)
deployment.apps/vllm-gpt-oss-20b created (dry run)
deployment.apps/vllm-gpt-oss-120b created (dry run)
```

판정: 모든 manifest가 구문 검증을 통과했다.

## 4. 단독 Pod 실험

### 4.1 Namespace, Service 및 단독 Pod 생성

명령어:

```bash
kubectl apply \
  -f /data4/vllm-selector-persistence-lab-20260803/00-namespace-service.yaml \
  -f /data4/vllm-selector-persistence-lab-20260803/01-standalone-pods.yaml
```

행위:

20B selector를 가진 Service와 20B·120B 단독 Pod를 생성했다.

결과:

```text
namespace/vllm-selector-lab created
service/vllm-model-switch-svc created
pod/vllm-gpt-oss-20b-standalone created
pod/vllm-gpt-oss-120b-standalone created
```

### 4.2 두 단독 Pod의 Ready 대기

명령어:

```bash
kubectl wait --for=condition=Ready \
  pod/vllm-gpt-oss-20b-standalone \
  pod/vllm-gpt-oss-120b-standalone \
  -n vllm-selector-lab --timeout=120s
```

행위:

두 Pod가 Service Endpoint로 등록될 수 있는 Ready 상태가 될 때까지 기다렸다.

결과:

```text
pod/vllm-gpt-oss-20b-standalone condition met
pod/vllm-gpt-oss-120b-standalone condition met
```

### 4.3 최초 20B 상태 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{" clusterIP="}{.spec.clusterIP}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"
```

행위:

Service의 최초 selector, EndpointSlice가 선택한 Pod 및 API 모델 ID를 확인했다.

결과:

```text
uid=d16f7758-33f6-4c70-996c-89d831c35cea
resourceVersion=2089612
selector={"app":"vllm-gpt-oss-20b"}
clusterIP=10.43.69.180

target=vllm-gpt-oss-20b-standalone
address=10.42.0.154
ready=true

model id=openai/gpt-oss-20b
```

판정: Service가 최초 설정대로 20B Pod를 호출했다.

### 4.4 Service selector를 20B에서 120B로 변경

명령어:

```bash
kubectl set selector service/vllm-model-switch-svc \
  -n vllm-selector-lab app=vllm-gpt-oss-120b
```

행위:

Service 객체의 `spec.selector`를 120B Label로 변경했다.

결과:

```text
service/vllm-model-switch-svc selector updated
```

### 4.5 120B 전환 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"
```

행위:

Service 객체는 교체되지 않고 selector와 Endpoint만 변경됐는지 확인했다.

결과:

```text
uid=d16f7758-33f6-4c70-996c-89d831c35cea
resourceVersion=2089661
selector={"app":"vllm-gpt-oss-120b"}

target=vllm-gpt-oss-120b-standalone
address=10.42.0.155
ready=true

model id=openai/gpt-oss-120b
```

판정: Service UID는 유지되고 selector, Endpoint 및 호출 모델만 120B로 변경됐다.

### 4.6 삭제 전 단독 Pod UID와 IP 기록

명령어:

```bash
kubectl get pods -n vllm-selector-lab -l management=standalone \
  -o custom-columns='NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP,READY:.status.containerStatuses[0].ready' \
  --no-headers
```

행위:

삭제 후 같은 이름의 Pod가 새로운 객체로 생성되는지 비교하기 위해 UID와 IP를 기록했다.

결과:

```text
vllm-gpt-oss-120b-standalone  8542c977-c782-4f9a-ae4f-b140a15c83d3  10.42.0.155  true
vllm-gpt-oss-20b-standalone   cce01e71-9a11-440b-aabf-1a7d33a49731  10.42.0.154  true
```

### 4.7 두 단독 Pod 삭제

명령어:

```bash
kubectl delete pod -n vllm-selector-lab \
  vllm-gpt-oss-20b-standalone \
  vllm-gpt-oss-120b-standalone \
  --wait=true
```

행위:

20B와 120B 단독 Pod를 모두 삭제했다. Service는 삭제하지 않았다.

결과:

```text
pod "vllm-gpt-oss-20b-standalone" deleted
pod "vllm-gpt-oss-120b-standalone" deleted
```

### 4.8 단독 Pod 삭제 직후 상태 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='endpointCount={range .items[*].endpoints[*]}x{end}{"\n"}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -sS --max-time 3 "http://${LAB_SVC_IP}:8011/v1/models"
```

행위:

Pod가 모두 없을 때 Service selector가 유지되는지와 호출 결과를 확인했다.

결과:

```text
uid=d16f7758-33f6-4c70-996c-89d831c35cea
resourceVersion=2089661
selector={"app":"vllm-gpt-oss-120b"}

Endpoint 개수=0
curl: Failed to connect to 10.43.69.180 port 8011
HTTP code=000
```

판정: Pod 삭제는 Service selector를 변경하지 않았다. 선택 가능한 Ready Pod가 없어서 Endpoint만 0개가 되고 호출은 실패했다.

### 4.9 단독 Pod 수동 재생성

명령어:

```bash
kubectl apply \
  -f /data4/vllm-selector-persistence-lab-20260803/01-standalone-pods.yaml
```

행위:

삭제한 두 단독 Pod를 같은 이미지, Label 및 API 모델 ID를 가진 manifest로 다시 생성했다.

결과:

```text
pod/vllm-gpt-oss-20b-standalone created
pod/vllm-gpt-oss-120b-standalone created
```

### 4.10 재생성한 Pod의 Ready 대기

명령어:

```bash
kubectl wait --for=condition=Ready \
  pod/vllm-gpt-oss-20b-standalone \
  pod/vllm-gpt-oss-120b-standalone \
  -n vllm-selector-lab --timeout=120s
```

행위:

새 Pod가 트래픽을 받을 수 있는 상태까지 기다렸다.

결과:

```text
pod/vllm-gpt-oss-20b-standalone condition met
pod/vllm-gpt-oss-120b-standalone condition met
```

### 4.11 새 단독 Pod UID·IP 및 Service 재연결 확인

명령어:

```bash
kubectl get pods -n vllm-selector-lab -l management=standalone \
  -o custom-columns='NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP,READY:.status.containerStatuses[0].ready' \
  --no-headers

kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"
```

행위:

재생성된 Pod가 새 UID·IP를 받았는지와 Service가 새 120B Endpoint를 자동으로 찾았는지 확인했다.

결과:

```text
120B 새 UID=18a2c229-6c26-4ce3-b185-2891c1cf5d6c  새 IP=10.42.0.157  Ready=true
20B 새 UID=0056467f-be6c-4897-9926-027bffb0db9b   새 IP=10.42.0.156  Ready=true

Service UID=d16f7758-33f6-4c70-996c-89d831c35cea
selector={"app":"vllm-gpt-oss-120b"}
Endpoint target=vllm-gpt-oss-120b-standalone
Endpoint address=10.42.0.157
Endpoint ready=true
model id=openai/gpt-oss-120b
```

판정: 단독 Pod는 수동으로 재생성해야 하지만, Service는 저장된 120B selector를 이용해 새 UID·IP의 120B Pod를 자동으로 다시 선택했다.

## 5. Deployment 실험

### 5.1 단독 Pod 제거

명령어:

```bash
kubectl delete \
  -f /data4/vllm-selector-persistence-lab-20260803/01-standalone-pods.yaml \
  --wait=true
```

행위:

동일 Label을 가진 단독 Pod와 Deployment Pod가 동시에 Service에 선택되는 것을 방지하기 위해 단독 Pod를 제거했다.

결과:

```text
pod "vllm-gpt-oss-20b-standalone" deleted
pod "vllm-gpt-oss-120b-standalone" deleted
```

### 5.2 20B·120B Deployment 생성

명령어:

```bash
kubectl apply \
  -f /data4/vllm-selector-persistence-lab-20260803/02-deployments.yaml
```

행위:

각각 `replicas: 1`인 20B·120B Deployment를 생성했다.

결과:

```text
deployment.apps/vllm-gpt-oss-20b created
deployment.apps/vllm-gpt-oss-120b created
```

### 5.3 Deployment rollout 완료 대기

명령어:

```bash
kubectl rollout status \
  deployment/vllm-gpt-oss-20b \
  deployment/vllm-gpt-oss-120b \
  -n vllm-selector-lab --timeout=120s
```

행위:

Deployment가 ReplicaSet과 Ready Pod를 정상적으로 생성할 때까지 기다렸다.

결과:

```text
deployment "vllm-gpt-oss-20b" successfully rolled out
deployment "vllm-gpt-oss-120b" successfully rolled out
```

### 5.4 삭제 전 Deployment·ReplicaSet·Pod 상태 기록

명령어:

```bash
kubectl get deployment,replicaset,pod -n vllm-selector-lab -o wide

kubectl get pods -n vllm-selector-lab -l management=deployment \
  -o custom-columns='NAME:.metadata.name,OWNER:.metadata.ownerReferences[0].name,UID:.metadata.uid,IP:.status.podIP,READY:.status.containerStatuses[0].ready' \
  --no-headers
```

행위:

Pod가 ReplicaSet 소유인지 확인하고 자동 재생성 전 이름, UID와 IP를 기록했다.

결과:

```text
120B Pod=vllm-gpt-oss-120b-7dc7b597d7-5wvs8
owner=vllm-gpt-oss-120b-7dc7b597d7
UID=cde74942-b6b0-416b-a222-a748b520734e
IP=10.42.0.158
Ready=true

20B Pod=vllm-gpt-oss-20b-6995b4b88f-dqbqz
owner=vllm-gpt-oss-20b-6995b4b88f
UID=1d8526b9-d643-4194-b067-d689f4b07cc1
IP=10.42.0.159
Ready=true
```

### 5.5 Deployment Pod 삭제 전 Service 호출 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'
```

행위:

Service가 120B Deployment Pod를 선택하고 있는지 확인했다.

결과:

```text
Service UID=d16f7758-33f6-4c70-996c-89d831c35cea
selector={"app":"vllm-gpt-oss-120b"}
Endpoint target=vllm-gpt-oss-120b-7dc7b597d7-5wvs8
Endpoint address=10.42.0.158
Endpoint ready=true
model id=openai/gpt-oss-120b
```

### 5.6 두 Deployment Pod 동시 삭제

명령어:

```bash
kubectl delete pod -n vllm-selector-lab \
  -l management=deployment --wait=true
```

행위:

20B와 120B Deployment가 생성한 Pod를 모두 삭제했다. Deployment와 ReplicaSet은 유지했다.

결과:

```text
pod "vllm-gpt-oss-120b-7dc7b597d7-5wvs8" deleted
pod "vllm-gpt-oss-20b-6995b4b88f-dqbqz" deleted
```

### 5.7 Deployment 자동복구 대기

명령어:

```bash
kubectl wait --for=condition=Available \
  deployment/vllm-gpt-oss-20b \
  deployment/vllm-gpt-oss-120b \
  -n vllm-selector-lab --timeout=120s
```

행위:

ReplicaSet이 별도 Pod YAML 적용 없이 새 Pod를 생성하고 Ready 상태가 될 때까지 기다렸다.

결과:

```text
deployment.apps/vllm-gpt-oss-20b condition met
deployment.apps/vllm-gpt-oss-120b condition met
```

### 5.8 새 Deployment Pod 및 120B 재연결 확인

명령어:

```bash
kubectl get pods -n vllm-selector-lab -l management=deployment \
  -o custom-columns='NAME:.metadata.name,OWNER:.metadata.ownerReferences[0].name,UID:.metadata.uid,IP:.status.podIP,READY:.status.containerStatuses[0].ready' \
  --no-headers

kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"
```

행위:

ReplicaSet이 생성한 새 Pod의 이름·UID·IP와 Service 재연결 결과를 확인했다.

결과:

```text
120B 새 Pod=vllm-gpt-oss-120b-7dc7b597d7-wxnt4
120B 새 UID=da85ea56-3bdf-43b0-894c-86af14bf2b4c
120B 새 IP=10.42.0.160

20B 새 Pod=vllm-gpt-oss-20b-6995b4b88f-h6q6t
20B 새 UID=ebce9fb5-6639-4c97-b6b9-281a62be6f98
20B 새 IP=10.42.0.161

Service UID=d16f7758-33f6-4c70-996c-89d831c35cea
selector={"app":"vllm-gpt-oss-120b"}
Endpoint target=vllm-gpt-oss-120b-7dc7b597d7-wxnt4
Endpoint address=10.42.0.160
Endpoint ready=true
model id=openai/gpt-oss-120b
```

판정: Deployment의 ReplicaSet이 Pod를 자동으로 복구했고 Service는 새 120B Pod를 자동으로 다시 선택했다.

## 6. 20B Service YAML 재적용 통제 실험

### 6.1 20B selector가 적힌 YAML 명시적 재적용

명령어:

```bash
kubectl apply \
  -f /data4/vllm-selector-persistence-lab-20260803/00-namespace-service.yaml
```

행위:

120B selector가 저장된 Service에 20B selector가 적힌 로컬 YAML을 사람이 명시적으로 다시 적용했다.

결과:

```text
namespace/vllm-selector-lab unchanged
service/vllm-model-switch-svc configured
```

### 6.2 Selector 회귀와 변경 주체 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"

kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='{range .metadata.managedFields[*]}manager={.manager}{" operation="}{.operation}{" time="}{.time}{"\n"}{end}'
```

행위:

Service의 selector, resourceVersion, Endpoint, 호출 모델 및 API 객체를 수정한 manager를 확인했다.

결과:

```text
Service UID=d16f7758-33f6-4c70-996c-89d831c35cea
resourceVersion: 2089661 → 2090092
selector={"app":"vllm-gpt-oss-20b"}
Endpoint target=vllm-gpt-oss-20b-6995b4b88f-h6q6t
Endpoint address=10.42.0.161
Endpoint ready=true
model id=openai/gpt-oss-20b
manager=kubectl-client-side-apply
operation=Update
```

판정: Kubernetes가 Pod 삭제 후 로컬 YAML을 자동 참조한 것이 아니다. 20B YAML을 명시적으로 다시 적용했기 때문에 Service가 20B로 변경됐고, 변경 주체도 `managedFields`에 남았다.

## 7. 실험 환경 정리 및 실서비스 검증

### 7.1 실험 Namespace 삭제

명령어:

```bash
kubectl delete namespace vllm-selector-lab --wait=true
```

행위:

이 실험에서 생성한 Namespace, Service, Deployment, ReplicaSet 및 Pod를 모두 정리했다.

결과:

```text
namespace "vllm-selector-lab" deleted
```

### 7.2 실험 Namespace 삭제 확인

명령어:

```bash
kubectl get namespace vllm-selector-lab --ignore-not-found
```

행위:

실험 리소스가 클러스터에 남아 있지 않은지 확인했다.

결과:

```text
출력 없음
```

판정: 실험 Namespace가 정상적으로 제거됐다.

### 7.3 실제 `slm-gpu` Service 최종 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n slm-gpu \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{" clusterIP="}{.spec.clusterIP}{"\n"}'

kubectl get endpointslice -n slm-gpu \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

curl -fsS --max-time 10 http://10.43.212.70:8011/v1/models
```

행위:

격리 실험이 실제 `slm-gpu` Service, Endpoint 및 vLLM API에 영향을 주지 않았는지 확인했다.

결과:

```text
Service UID=c61af456-7558-4f19-ab36-299cce825278
resourceVersion=1423056
selector={"app":"vllm-gpt-oss-120b"}
clusterIP=10.43.212.70

Endpoint target=vllm-gpt-oss-120b
Endpoint address=10.42.0.135
Endpoint ready=true

model id=openai/gpt-oss-120b
```

판정: 실제 Service는 실험 전후 모두 120B를 정상 호출했다.

## 8. Service 삭제·재생성 추가 실험

이 실험은 2026-08-03 14:15 KST에 추가로 수행했다. Pod가 아니라 Service 객체 자체를 삭제했을 때 기존 selector가 어떻게 되는지 검증했다.

### 8.1 실험 Service와 단독 Pod 재구성

명령어:

```bash
kubectl apply \
  -f /data4/vllm-selector-persistence-lab-20260803/00-namespace-service.yaml \
  -f /data4/vllm-selector-persistence-lab-20260803/01-standalone-pods.yaml

kubectl wait --for=condition=Ready \
  pod/vllm-gpt-oss-20b-standalone \
  pod/vllm-gpt-oss-120b-standalone \
  -n vllm-selector-lab --timeout=120s
```

행위:

20B selector가 적힌 Service와 두 단독 Pod를 다시 생성하고 Ready 상태까지 기다렸다.

결과:

```text
namespace/vllm-selector-lab created
service/vllm-model-switch-svc created
pod/vllm-gpt-oss-20b-standalone created
pod/vllm-gpt-oss-120b-standalone created
pod/vllm-gpt-oss-20b-standalone condition met
pod/vllm-gpt-oss-120b-standalone condition met
```

### 8.2 재구성한 Service의 최초 20B 상태 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{" clusterIP="}{.spec.clusterIP}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"
```

행위:

Service 삭제 실험을 시작하기 전에 YAML에 적힌 20B selector와 호출 결과를 확인했다.

결과:

```text
Service UID=c6c8d4ea-e685-4c07-bb35-69da83bb7156
resourceVersion=2092509
selector={"app":"vllm-gpt-oss-20b"}
clusterIP=10.43.241.181
Endpoint target=vllm-gpt-oss-20b-standalone
Endpoint address=10.42.0.162
Endpoint ready=true
model id=openai/gpt-oss-20b
```

### 8.3 Service selector를 120B로 변경

명령어:

```bash
kubectl set selector service/vllm-model-switch-svc \
  -n vllm-selector-lab app=vllm-gpt-oss-120b
```

행위:

Service를 삭제하기 전 라이브 selector를 YAML의 20B와 다른 120B로 변경했다.

결과:

```text
service/vllm-model-switch-svc selector updated
```

### 8.4 Service 삭제 전 120B 상태와 Pod 객체 기록

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{" clusterIP="}{.spec.clusterIP}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"

kubectl get pods -n vllm-selector-lab \
  -o custom-columns='NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP,READY:.status.containerStatuses[0].ready' \
  --no-headers
```

행위:

삭제 대상 Service의 UID·ClusterIP·120B selector와 삭제하지 않을 두 Pod의 UID·IP를 기록했다.

결과:

```text
Service UID=c6c8d4ea-e685-4c07-bb35-69da83bb7156
resourceVersion=2092561
selector={"app":"vllm-gpt-oss-120b"}
clusterIP=10.43.241.181
Endpoint target=vllm-gpt-oss-120b-standalone
Endpoint address=10.42.0.163
Endpoint ready=true
model id=openai/gpt-oss-120b

120B Pod UID=f449a68e-bcf7-49aa-a33e-0791e01dc263
120B Pod IP=10.42.0.163
120B Ready=true

20B Pod UID=99e0048e-0202-459e-9910-452a75a76999
20B Pod IP=10.42.0.162
20B Ready=true
```

### 8.5 Service 객체만 삭제

명령어:

```bash
kubectl delete service vllm-model-switch-svc \
  -n vllm-selector-lab --wait=true
```

행위:

20B·120B Pod는 유지하고 120B selector가 저장된 Service 객체만 삭제했다.

결과:

```text
service "vllm-model-switch-svc" deleted from vllm-selector-lab namespace
```

### 8.6 Service 삭제 직후 객체·Endpoint·Pod·호출 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc -o name

kubectl get pods -n vllm-selector-lab \
  -o custom-columns='NAME:.metadata.name,UID:.metadata.uid,IP:.status.podIP,READY:.status.containerStatuses[0].ready' \
  --no-headers

curl -sS --max-time 3 \
  -o /dev/null -w 'http_code=%{http_code}\n' \
  http://10.43.241.181:8011/v1/models
```

행위:

Service 삭제 후 기존 120B selector를 가진 객체가 남아 있는지, EndpointSlice가 제거됐는지, Pod는 유지되는지, 이전 ClusterIP가 동작하는지 확인했다.

결과:

```text
Error from server (NotFound): services "vllm-model-switch-svc" not found
EndpointSlice 출력 없음

120B Pod UID=f449a68e-bcf7-49aa-a33e-0791e01dc263
120B Pod IP=10.42.0.163
120B Ready=true

20B Pod UID=99e0048e-0202-459e-9910-452a75a76999
20B Pod IP=10.42.0.162
20B Ready=true

curl: Connection timed out after 3001 milliseconds
HTTP code=000
```

판정: Service 삭제와 함께 기존 120B selector, Service UID, ClusterIP 사용 권한 및 EndpointSlice가 사라졌다. Pod는 Service와 독립된 객체이므로 변경 없이 유지됐다. Service는 자동으로 다시 만들어지지 않았다.

### 8.7 20B Service YAML로 새 Service 생성

명령어:

```bash
kubectl apply \
  -f /data4/vllm-selector-persistence-lab-20260803/00-namespace-service.yaml
```

행위:

Service가 없는 상태에서 20B selector가 적힌 기존 YAML을 적용했다.

결과:

```text
namespace/vllm-selector-lab unchanged
service/vllm-model-switch-svc created
```

### 8.8 새 Service UID·ClusterIP·20B 호출 확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{" clusterIP="}{.spec.clusterIP}{"\n"}'

kubectl get endpointslice -n vllm-selector-lab \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

LAB_SVC_IP=$(kubectl get service vllm-model-switch-svc \
  -n vllm-selector-lab -o jsonpath='{.spec.clusterIP}')
curl -fsS --max-time 5 "http://${LAB_SVC_IP}:8011/v1/models"

kubectl get service vllm-model-switch-svc -n vllm-selector-lab \
  -o jsonpath='{range .metadata.managedFields[*]}manager={.manager}{" operation="}{.operation}{" time="}{.time}{"\n"}{end}'
```

행위:

재생성된 Service가 이전 객체를 복구한 것인지, YAML을 기준으로 완전히 새 객체가 생성된 것인지 확인했다.

결과:

```text
이전 Service UID=c6c8d4ea-e685-4c07-bb35-69da83bb7156
새 Service UID=7c8a2d8d-56f9-4e03-9bdd-5fdfd87c85a9

이전 ClusterIP=10.43.241.181
새 ClusterIP=10.43.45.26

새 resourceVersion=2092618
selector={"app":"vllm-gpt-oss-20b"}
Endpoint target=vllm-gpt-oss-20b-standalone
Endpoint address=10.42.0.162
Endpoint ready=true
model id=openai/gpt-oss-20b
manager=kubectl-client-side-apply
```

판정: 같은 이름으로 생성했지만 UID와 ClusterIP가 다른 새 Service 객체다. 삭제 전 라이브 120B selector는 복원되지 않았고, 재생성에 사용한 YAML의 20B selector가 적용됐다.

### 8.9 추가 실험 Namespace 정리

명령어:

```bash
kubectl delete namespace vllm-selector-lab --wait=true
kubectl get namespace vllm-selector-lab --ignore-not-found
```

행위:

Service 삭제·재생성 추가 실험에서 생성한 모든 격리 리소스를 제거했다.

결과:

```text
namespace "vllm-selector-lab" deleted
namespace 조회 출력 없음
```

### 8.10 실제 `slm-gpu` Service 재확인

명령어:

```bash
kubectl get service vllm-model-switch-svc -n slm-gpu \
  -o jsonpath='uid={.metadata.uid}{" resourceVersion="}{.metadata.resourceVersion}{" selector="}{.spec.selector}{" clusterIP="}{.spec.clusterIP}{"\n"}'

kubectl get endpointslice -n slm-gpu \
  -l kubernetes.io/service-name=vllm-model-switch-svc \
  -o jsonpath='{range .items[*].endpoints[*]}target={.targetRef.name}{" address="}{.addresses[0]}{" ready="}{.conditions.ready}{"\n"}{end}'

curl -fsS --max-time 10 http://10.43.212.70:8011/v1/models
```

행위:

추가 실험 정리 후 실제 Service가 계속 120B를 호출하는지 최종 확인했다.

결과:

```text
Service UID=c61af456-7558-4f19-ab36-299cce825278
resourceVersion=1423056
selector={"app":"vllm-gpt-oss-120b"}
clusterIP=10.43.212.70
Endpoint target=vllm-gpt-oss-120b
Endpoint address=10.42.0.135
Endpoint ready=true
model id=openai/gpt-oss-120b
```

판정: 격리된 추가 실험은 실제 `slm-gpu` Service에 영향을 주지 않았다.

## 9. 최종 결론

1. Service selector는 Service API 객체의 지속 상태다.
2. 단독 Pod 삭제 시 selector는 유지되지만 Pod는 자동복구되지 않는다.
3. 단독 Pod를 같은 Label로 수동 재생성하면 Service가 새 UID·IP를 자동으로 찾는다.
4. Deployment Pod 삭제 시 ReplicaSet이 `Deployment.spec.template`을 기준으로 자동복구한다.
5. Deployment로 생성된 새 Pod도 Label과 Ready 조건이 맞으면 기존 Service에 자동 연결된다.
6. 20B YAML을 명시적으로 재적용하면 Service가 20B로 변경되며 변경 manager도 API 객체에 기록된다.
7. Pod 삭제나 재생성만으로 selector가 20B로 자동 회귀하는 현상은 발생하지 않았다.
8. Service 객체를 삭제하면 그 객체에 저장된 selector와 UID도 함께 사라지고 EndpointSlice가 제거된다.
9. Service를 같은 이름으로 다시 만들어도 새 UID가 부여되며 ClusterIP도 달라질 수 있다.
10. Service 재생성 시에는 삭제 전 라이브 selector가 아니라 새 생성 명령이나 YAML의 selector가 적용된다.

## 10. 관련 파일

- `00-namespace-service.yaml`: 최초 20B selector Service
- `01-standalone-pods.yaml`: 20B·120B 단독 Pod
- `02-deployments.yaml`: 20B·120B Deployment
- `RESULTS.md`: 실험 결과 요약
- `COMMAND_ACTION_RESULT_HISTORY.md`: 명령어·행위·결과 상세 이력
