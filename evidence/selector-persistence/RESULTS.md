# Kubernetes Service Selector Persistence Lab Results

- 실행 일시: 2026-08-03 13:43 KST
- 실험 namespace: `vllm-selector-lab`
- 실서비스 namespace: `slm-gpu` (변경하지 않음)
- 사용 이미지: `rocky98-vllm:0.23.0-py31212-pip-removed`
- 확인 imageID: `sha256:20db5e8d565abc887dcd617e908436644c29d0692be8bec3f1925fbc98cc7005`
- 실험 목적: 모델 로딩이 아니라 Service selector의 저장, EndpointSlice 변경, Pod 재생성 후 재연결 동작 검증
- 상세 실행 이력: [COMMAND_ACTION_RESULT_HISTORY.md](./COMMAND_ACTION_RESULT_HISTORY.md)

## 1. 단독 Pod 실험

초기 상태:

- Service UID: `d16f7758-33f6-4c70-996c-89d831c35cea`
- selector: `app=vllm-gpt-oss-20b`
- Endpoint: `vllm-gpt-oss-20b-standalone`, `192.0.2.154`, Ready
- `/v1/models`: `openai/gpt-oss-20b`

`kubectl set selector` 실행 후:

- Service UID: 변경 없음
- selector: `app=vllm-gpt-oss-120b`
- Endpoint: `vllm-gpt-oss-120b-standalone`, `192.0.2.155`, Ready
- `/v1/models`: `openai/gpt-oss-120b`

두 단독 Pod 삭제 후:

- Service UID: 변경 없음
- selector: `app=vllm-gpt-oss-120b` 유지
- Endpoint: 0개
- HTTP 호출: 연결 실패
- Pod 자동복구: 없음

같은 Pod manifest 수동 재적용 후:

- 120B 이전 UID/IP: `8542c977-c782-4f9a-ae4f-b140a15c83d3`, `192.0.2.155`
- 120B 새 UID/IP: `18a2c229-6c26-4ce3-b185-2891c1cf5d6c`, `192.0.2.157`
- 20B 이전 UID/IP: `cce01e71-9a11-440b-aabf-1a7d33a49731`, `192.0.2.154`
- 20B 새 UID/IP: `0056467f-be6c-4897-9926-027bffb0db9b`, `192.0.2.156`
- Service selector: `app=vllm-gpt-oss-120b` 유지
- Endpoint: 새 120B Pod로 자동 변경
- `/v1/models`: `openai/gpt-oss-120b`

판정: 단독 Pod는 수동 재생성이 필요하지만 Service selector는 Pod 삭제와 무관하게 유지되며, 같은 Label의 새 Ready Pod를 자동으로 다시 선택한다.

## 2. Deployment 실험

삭제 전:

- 120B Pod: `vllm-gpt-oss-120b-7dc7b597d7-5wvs8`
- 120B UID/IP: `cde74942-b6b0-416b-a222-a748b520734e`, `192.0.2.158`
- 20B Pod: `vllm-gpt-oss-20b-6995b4b88f-dqbqz`
- 20B UID/IP: `1d8526b9-d643-4194-b067-d689f4b07cc1`, `192.0.2.159`
- Service selector: `app=vllm-gpt-oss-120b`
- `/v1/models`: `openai/gpt-oss-120b`

두 Deployment Pod 삭제 후:

- ReplicaSet이 별도 `kubectl apply` 없이 두 Pod를 자동 생성
- 새 120B Pod: `vllm-gpt-oss-120b-7dc7b597d7-wxnt4`
- 새 120B UID/IP: `da85ea56-3bdf-43b0-894c-86af14bf2b4c`, `192.0.2.160`
- 새 20B Pod: `vllm-gpt-oss-20b-6995b4b88f-h6q6t`
- 새 20B UID/IP: `ebce9fb5-6639-4c97-b6b9-281a62be6f98`, `192.0.2.161`
- Service UID: 변경 없음
- Service selector: `app=vllm-gpt-oss-120b` 유지
- Endpoint: 새 120B Pod로 자동 변경
- `/v1/models`: `openai/gpt-oss-120b`

판정: Deployment에서는 ReplicaSet이 `Deployment.spec.template`을 이용해 Pod를 자동복구하고, Service는 새 Pod의 Label과 Ready 상태를 보고 다시 연결한다.

## 3. 20B Service YAML 명시적 재적용 실험

120B selector 상태에서 `00-namespace-service.yaml`을 명시적으로 다시 적용했다.

- Service UID: 변경 없음
- resourceVersion: `2089661`에서 `2090092`로 변경
- selector: `app=vllm-gpt-oss-20b`로 변경
- Endpoint: 새 20B Deployment Pod
- `/v1/models`: `openai/gpt-oss-20b`
- managedFields manager: `kubectl-client-side-apply`

판정: Pod 삭제나 재생성은 selector를 회귀시키지 않는다. 20B가 적힌 Service YAML을 실제로 다시 적용했을 때만 20B로 변경됐으며, 변경 주체도 API 객체의 managedFields에 남았다.

## 4. Service 삭제·재생성 실험

120B selector 상태에서 Pod는 유지하고 Service 객체만 삭제했다.

삭제 전:

- Service UID: `c6c8d4ea-e685-4c07-bb35-69da83bb7156`
- selector: `app=vllm-gpt-oss-120b`
- ClusterIP: `198.51.100.181`
- Endpoint: `vllm-gpt-oss-120b-standalone`, `192.0.2.163`, Ready
- `/v1/models`: `openai/gpt-oss-120b`

Service 삭제 후:

- Service 조회: `NotFound`
- EndpointSlice: 없음
- 이전 ClusterIP 호출: timeout, HTTP code `000`
- 20B·120B Pod: UID, IP 및 Ready 상태 모두 유지
- Service 자동복구: 없음

20B Service YAML 재적용 후:

- 이전 Service UID: `c6c8d4ea-e685-4c07-bb35-69da83bb7156`
- 새 Service UID: `7c8a2d8d-56f9-4e03-9bdd-5fdfd87c85a9`
- 이전 ClusterIP: `198.51.100.181`
- 새 ClusterIP: `198.51.100.26`
- selector: `app=vllm-gpt-oss-20b`
- Endpoint: `vllm-gpt-oss-20b-standalone`, `192.0.2.162`, Ready
- `/v1/models`: `openai/gpt-oss-20b`
- managedFields manager: `kubectl-client-side-apply`

판정: Service를 삭제하면 라이브 120B selector도 Service 객체와 함께 사라진다. 같은 이름으로 다시 생성해도 새 UID를 가진 별도 객체이며, 재생성에 사용한 YAML의 20B selector가 적용됐다. ClusterIP도 새 값으로 변경됐다.

## 최종 결론

1. `kubectl set selector` 명령 자체는 한 번 실행되지만 결과는 Service API 객체의 지속 상태다.
2. Pod가 모두 없어지면 selector는 유지되고 Endpoint만 0개가 된다.
3. 단독 Pod는 사람이 다시 만들어야 하고, Deployment Pod는 ReplicaSet이 자동으로 다시 만든다.
4. 두 경우 모두 새 Pod의 UID/IP가 바뀌어도 Label이 같고 Ready면 120B로 다시 연결된다.
5. 20B로 회귀했다면 Kubernetes가 로컬 YAML을 자동으로 찾은 것이 아니라, 사람이나 GitOps 등의 주체가 Service YAML을 재적용하거나 Service를 수정한 것이다.
6. Service 객체를 삭제하면 저장돼 있던 selector도 함께 삭제되고 Service는 자동으로 다시 생성되지 않는다.
7. Service 재생성 시 삭제 전 라이브 값이 아니라 재생성 YAML이나 명령의 selector가 적용된다.

## 제한사항

이 실험은 실제 20B/120B 가중치를 GPU에 로딩하지 않았다. 현재 운영 이미지 안에서 경량 HTTP 응답기를 실행해 Kubernetes Service/Label/Selector/EndpointSlice/Pod 복구 동작만 독립적으로 검증했다. 실제 모델의 로딩 시간, GPU 메모리 부족, vLLM readiness 실패는 별도 통합 실험 대상이다.
