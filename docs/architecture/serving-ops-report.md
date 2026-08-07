# SLM ServingOps


## 0. 가장 쉽게 이해하는 Kubernetes·KServe·LLM 서빙 용어

### 0.1 먼저 네 문장만 기억하기

1. **Pod는 실제 프로그램이 실행되는 곳이다.**
2. **Service는 Pod를 찾아가기 위한 고정 주소다.**
3. **Deployment는 정해진 개수의 Pod를 만들고 계속 살려두는 관리자다.**
4. **KServe는 모델용 Deployment·Service·Pod를 만들어 관리하는 모델 서빙 체계다.**

Service가 직접 추론하거나 응답을 만들지는 않는다. Service가 Ready Pod로 요청을 전달하면, Pod 안의 Smoke App·LiteLLM·vLLM 같은 실제 프로그램이 요청을 처리한다.

### 0.2 현재 구성요소를 정확히 구분하면

| 부르는 이름 | 실제 구성 | 하는 일 |
|---|---|---|
| Smoke Test App | Deployment + Service + Pod | HelpNow의 모델 호출을 재현하고 성공 여부를 검사 |
| LiteLLM | Deployment + Service + Pod | 고정 Endpoint 제공, 인증, 논리 Model ID 변환, 120B/20B 라우팅 |
| KServe | KServe Controller Pod + CRD | InferenceService를 보고 모델용 Deployment·Service·Pod를 생성·복구 |
| Predictor Service | KServe가 만든 Kubernetes Service | LiteLLM 요청을 Ready vLLM Pod로 전달 |
| vLLM | Predictor Pod 안에서 실행되는 모델 서버 프로세스 | GPU로 실제 모델 추론을 수행하고 응답 생성 |

현재 요청 경로를 한 줄로 쓰면 다음과 같다.

```text
사용자
→ Smoke Service
→ Smoke Pod
→ LiteLLM Service
→ LiteLLM Pod
→ KServe가 만든 Predictor Service
→ vLLM Pod
→ GPU 추론
→ 응답 반환
```

KServe Controller는 이 요청 경로에 들어가지 않는다. 옆에서 Predictor Deployment·Service·Pod가 존재하고 정상 상태를 유지하도록 관리한다.

### 0.3 Cluster, Node, Image, Container, Pod

| 용어 | 아주 쉬운 의미 | 현재 예시 |
|---|---|---|
| Cluster | 여러 Node와 Kubernetes 관리 기능을 하나로 묶은 전체 환경 | 현재 k3s 클러스터 |
| Node | Pod가 실제로 실행되는 서버 | `a101-ws-c621e-sage-series` |
| GPU Node | GPU가 장착되어 모델 추론 Pod를 실행할 수 있는 Node | 현재 A101 서버 |
| Image | 프로그램과 라이브러리를 묶어둔 실행 패키지 | `rocky98-vllm@sha256:...` |
| Container | Image를 실행해 만든 격리된 프로세스 환경 | vLLM Container |
| Pod | Kubernetes에서 Container를 실행하는 최소 배치 단위 | `gpt-oss-120b-predictor-...` Pod |
| Replica | 동일한 역할을 수행하는 Pod 한 개 | `replicas:1`이면 Pod 한 개 유지 |

```text
Node
└─ Pod
   └─ Container
      └─ 실제 프로세스: Smoke App / LiteLLM / vLLM
```

Image는 저장된 실행 패키지이고, Container는 그 Image를 실제로 실행한 상태다. Pod는 Container를 Kubernetes가 배치하고 관리할 수 있도록 감싼 단위다.

### 0.4 Deployment와 ReplicaSet

| 용어 | 아주 쉬운 의미 | 장애가 발생하면 |
|---|---|---|
| Deployment | 원하는 Pod 개수와 배포 방법을 선언 | Pod가 사라지면 다시 만들도록 관리 |
| ReplicaSet | Deployment 지시에 따라 현재 세대의 Pod 개수를 유지 | 부족한 Pod 생성 |
| Pod | 실제 애플리케이션 실행 위치 | 삭제되면 상위 Deployment가 새 Pod 생성 |

```text
Deployment
  → ReplicaSet
    → Pod
      → Container
        → vLLM process
```

Deployment는 요청을 받는 네트워크 주소가 아니므로 `Deployment 포트`라고 부르지 않는다. Pod Template 안에 Container가 사용할 포트를 기록할 수 있지만, 호출자가 사용하는 고정 주소와 포트는 Service가 제공한다.

### 0.5 Kubernetes Service

Service는 수시로 이름과 IP가 바뀌는 Pod 대신 사용하는 고정 접속 창구다.

| Service가 제공하는 것 | 설명 |
|---|---|
| DNS | 애플리케이션이 사용하는 고정 이름 |
| ClusterIP | 클러스터 내부의 고정 가상 IP |
| Service Port | 호출자가 접속하는 대표 포트 |
| Selector | 요청을 전달할 Pod를 찾는 Label 조건 |
| EndpointSlice 연결 | 현재 Ready 상태인 실제 Pod IP와 Port 목록 |

```text
gpt-oss-120b-predictor.slm-gpu.svc.cluster.local:80
  → Ready Endpoint 선택
  → vLLM Pod IP:8000
```

Service는 JSON, Prompt, Model ID 또는 추론 결과를 이해하지 않는다. 네트워크 연결을 올바른 Ready Pod로 전달하는 역할만 한다.

### 0.6 Service 종류

| 종류 | 접근 범위 | 현재 예시 |
|---|---|---|
| ClusterIP | 클러스터 내부에서만 접근 | LiteLLM `10.43.31.210:4000`, Predictor `:80` |
| NodePort | Node의 특정 포트를 통해 외부에서 접근 | Smoke App `:30085` |
| LoadBalancer | 외부 Load Balancer 주소를 Service와 연결 | 현재 실험에서는 사용하지 않음 |

```text
외부 Envoy
  → NodeIP:30085
  → Smoke Service:8080
  → Smoke Pod:8080
```

### 0.7 Port, Target Port, Container Port

| 용어 | 누가 사용하나 | 현재 예시 |
|---|---|---|
| `port` | Service를 호출하는 클라이언트 | Predictor Service `80` |
| `targetPort` | Service가 실제 Pod에 전달할 목적지 | vLLM Pod `8000` |
| `containerPort` | Pod 안 프로그램이 듣는 포트를 설명 | vLLM Container `8000` |
| `nodePort` | 클러스터 외부에서 Node로 들어오는 포트 | Smoke `30085` |

`Predictor :80`은 vLLM이 80번 포트에서 실행된다는 뜻이 아니다.

```text
LiteLLM이 호출: Predictor Service:80
Kubernetes가 전달: vLLM Pod:8000
vLLM이 실제 수신: Container:8000
```

### 0.8 Label, Selector, EndpointSlice

| 용어 | 아주 쉬운 의미 | 예시 |
|---|---|---|
| Label | Pod에 붙이는 분류표 | `app=isvc.gpt-oss-120b-predictor` |
| Selector | 어떤 Label의 Pod를 선택할지 정하는 지속 규칙 | Service가 120B Pod 선택 |
| Endpoint | Service가 현재 요청을 보낼 수 있는 실제 `Pod IP:Port` | `10.42.0.178:8000` |
| EndpointSlice | 여러 Endpoint를 나누어 저장하는 Kubernetes 객체 | Ready vLLM Pod 목록 |

```text
Service selector
  → Label이 일치하는 Pod 검색
  → Ready Pod만 EndpointSlice에 등록
  → 해당 Pod IP:Port로 요청 전달
```

Pod를 삭제해 새 Pod가 만들어지면 Pod 이름과 IP는 바뀔 수 있다. 새 Pod가 같은 Label을 가지고 Ready 상태가 되면 EndpointSlice가 자동 갱신되므로 Service 주소는 바뀌지 않는다.

### 0.9 Health Probe와 Ready

| 용어 | 확인 목적 | 실패했을 때 |
|---|---|---|
| Startup Probe | 애플리케이션 초기 기동이 끝났는지 확인 | 충분한 기동 시간을 기다림 |
| Readiness Probe | 지금 요청을 받을 준비가 됐는지 확인 | Service Endpoint에서 제외 |
| Liveness Probe | 프로세스가 고장 나지 않고 살아 있는지 확인 | Container 재시작 가능 |
| Ready Pod | Readiness 검사를 통과한 Pod | Service가 요청 전달 가능 |

현재 vLLM은 Pod의 `:8000/health`를 이용해 기동 및 Ready 상태를 확인한다.

### 0.10 Namespace

Namespace는 클러스터 안에서 객체를 목적별로 묶는 논리적인 폴더와 비슷하다.

| Namespace | 현재 주요 구성 |
|---|---|
| `slm-cicd-lab` | Smoke Test App |
| `slm-gateway` | LiteLLM |
| `slm-gpu` | 120B·20B InferenceService와 vLLM Predictor |
| `kserve` | KServe Controller |

Namespace가 다르더라도 DNS와 NetworkPolicy가 허용하면 서로 통신할 수 있다. Namespace 자체만으로 네트워크가 완전히 차단되지는 않는다.

### 0.11 ConfigMap과 Secret

| 용어 | 저장 대상 | 현재 예시 |
|---|---|---|
| ConfigMap | 일반 설정 파일과 환경값 | LiteLLM `config.yaml` |
| Secret | API Key, Password 같은 민감값 | `LITELLM_MASTER_KEY`, `VLLM_API_KEY` |

ConfigMap과 Secret은 GPU Node에서 실행되는 프로그램이 아니라 Kubernetes API에 저장된 클러스터 객체다. Pod가 필요할 때 Volume이나 환경변수로 읽는다.

### 0.12 Kubernetes 객체

Kubernetes 객체는 Kubernetes API에 저장된 선언 및 상태 정보다.

```text
실제로 실행되는 것
- Pod 안의 Container 프로세스

API에 저장되는 관리 객체
- Deployment
- Service
- ConfigMap
- Secret
- EndpointSlice
- InferenceService
```

Service나 EndpointSlice가 특정 GPU Node에서 애플리케이션으로 실행되는 것은 아니다. Service의 실제 네트워크 전달은 각 Node의 Kubernetes 네트워크 구성요소가 처리한다.

### 0.13 Kubernetes Control Plane과 KServe Control Plane

| 구분 | 구성 | 역할 |
|---|---|---|
| Kubernetes Control Plane | API Server, etcd, Scheduler, Controller Manager | 클러스터 전체 객체와 Pod 배치를 관리 |
| KServe Control Plane | KServe Controller | InferenceService를 모델용 Deployment·Service로 변환하고 상태 유지 |

현재 KServe Controller Pod는 단일 Node인 `a101-ws-c621e-sage-series`에서 실행되지만 GPU는 사용하지 않는다. Node가 여러 개라면 일반 CPU Node에 배치해도 된다.

### 0.14 Controller와 Reconcile

| 용어 | 아주 쉬운 의미 |
|---|---|
| Controller | 선언한 목표와 실제 상태를 계속 비교하는 관리자 프로그램 |
| Reconcile | 목표와 실제 상태의 차이를 찾아 맞추는 반복 동작 |

예를 들어 `replicas:1`인데 Pod가 삭제되면 Controller 계층이 이를 발견하고 새 Pod를 생성하여 다시 한 개로 맞춘다.

### 0.15 CRD와 InferenceService

| 용어 | 의미 |
|---|---|
| CRD | Kubernetes에 새로운 종류의 객체를 추가하는 확장 정의 |
| InferenceService | KServe가 제공하는 모델 서빙용 사용자 정의 객체 |

```text
InferenceService YAML
  → KServe Controller가 읽음
  → Predictor Deployment 생성
  → Predictor Service 생성
  → ReplicaSet과 vLLM Pod 생성
```

InferenceService 자체가 추론 요청을 받거나 GPU 추론을 수행하지는 않는다.

### 0.16 KServe와 Predictor

| 용어 | 의미 |
|---|---|
| KServe | Kubernetes에서 모델 서빙 객체의 생명주기를 관리하는 플랫폼 |
| Predictor | KServe에서 실제 추론을 담당하는 구성요소 역할 이름 |
| Predictor Deployment | vLLM Pod를 생성·유지하는 Deployment |
| Predictor Service | LiteLLM 요청을 Ready vLLM Pod로 전달하는 Service |

`gpt-oss-120b-predictor`라는 이름은 Deployment와 Service 양쪽에 나타날 수 있다. 이름이 같아도 객체 종류와 역할은 다르다.

```text
Deployment/gpt-oss-120b-predictor
  = vLLM Pod를 생성하고 유지

Service/gpt-oss-120b-predictor
  = vLLM Pod를 찾아가는 고정 주소
```

### 0.17 Smoke Test App

Smoke Test App은 HelpNow가 OpenAI 호환 모델 API를 호출하는 상황을 재현하고 `/v1/models`, `/v1/chat/completions` 결과와 응답시간을 검사한다.

```text
Deployment: Smoke Pod 유지
Service: Smoke Pod의 고정 주소 제공
Pod: 실제 Smoke API 실행
```

Smoke Test App은 최종 운영 LLM Gateway가 아니라 HelpNow 호출을 대신하는 실험용 호출자다.

### 0.18 LiteLLM

LiteLLM은 OpenAI 호환 LLM Gateway 및 Router 애플리케이션이다.

| 기능 | 설명 |
|---|---|
| 고정 Endpoint | 호출자는 `litellm-proxy:4000`만 사용 |
| 인증 | Bearer Key 확인 |
| 논리 Model ID | 업무용 ID를 실제 모델과 분리 |
| Routing | 요청을 120B 또는 다른 Provider로 전달 |
| Fallback | Primary 실패 시 20B로 새 요청 생성 |
| 응답 헤더 | 실제 Backend와 Fallback 횟수 기록 |

```text
Deployment: LiteLLM Pod 유지
Service: litellm-proxy:4000 고정 주소
Pod: 실제 LiteLLM Router 프로세스 실행
```

현재는 단일 Node라 LiteLLM도 GPU Node에서 실행되지만 GPU를 사용하지 않는다. 여러 Node가 있다면 일반 CPU Node에 배치하는 것이 일반적이다.

### 0.19 vLLM

vLLM은 GPU에서 LLM을 로딩하고 실제 추론을 수행하는 모델 서버다.

| vLLM이 하는 일 | 설명 |
|---|---|
| 모델 로딩 | 모델 파일을 GPU 메모리에 로딩 |
| API 제공 | `/v1/models`, `/v1/chat/completions` 제공 |
| 토크나이징 | Prompt를 Token으로 변환 |
| GPU 추론 | 다음 Token을 계산하여 답변 생성 |
| 응답 반환 | JSON 또는 Streaming chunk 반환 |

KServe가 vLLM을 대신 추론하는 것이 아니다. KServe는 vLLM Pod의 생성과 복구를 관리하고, vLLM이 실제 추론을 수행한다.

### 0.20 L4와 Envoy Gateway

| 용어 | 아주 쉬운 의미 | 현재 구상에서 역할 |
|---|---|---|
| L4 | IP와 Port를 기준으로 TCP 연결을 분배 | 외부 `VIP:443` 연결을 Envoy로 전달 |
| Envoy Gateway | HTTP/HTTPS 내용을 이해하는 Gateway·Proxy | TLS 종료, Host/Path 확인, Smoke NodePort로 라우팅 |

```text
사용자 HTTPS:443
  → L4 VIP:443
  → Envoy Gateway
  → Kubernetes NodePort:30085
```

L4와 Envoy의 실제 Listener 정보는 Kubernetes 내부 객체가 아니라 사용자가 제공한 외부 인프라 구상도를 기준으로 한다.

### 0.21 API, Endpoint, Base URL

| 용어 | 의미 | 예시 |
|---|---|---|
| API | 프로그램끼리 요청과 응답을 주고받는 규칙 | OpenAI 호환 API |
| Endpoint | 실제 호출할 `주소 + 포트 + 경로` | `litellm-proxy:4000/v1/chat/completions` |
| Base URL | 여러 API 경로가 공유하는 기본 주소 | `http://litellm-proxy...:4000/v1` |
| Path | 주소 뒤에 붙는 기능별 경로 | `/v1/models`, `/v1/chat/completions` |

### 0.22 HTTP, JSON, SSE

| 용어 | 의미 |
|---|---|
| HTTP/HTTPS | 애플리케이션끼리 요청과 응답을 전달하는 통신 규칙 |
| JSON | Model ID, messages, 설정과 결과를 표현하는 데이터 형식 |
| SSE | 한 HTTP 연결에서 생성되는 Token 조각을 순서대로 전달하는 스트리밍 방식 |

현재 `/smoke-run-full`은 `stream:true`를 보내지 않고 전체 JSON 응답을 받은 후 검사 결과로 가공한다. SSE는 LiteLLM과 vLLM이 지원할 수 있지만 별도의 Streaming 실험이 필요하다.

### 0.23 Model ID와 Served Model Name

| 구분 | 누가 사용하나 | 현재 예시 |
|---|---|---|
| 표시 이름 | 사용자 화면 | HelpNow 화면에 보이는 모델 이름 |
| 논리 Model ID | HelpNow·LiteLLM | `helpnow-reasoning-v1` |
| Provider Model | LiteLLM 설정 | `hosted_vllm/openai/gpt-oss-120b` |
| Served Model Name | vLLM API | `openai/gpt-oss-120b` |
| Model Info ID | LiteLLM 관측·식별 | `kserve-gpt-oss-120b` |

호출자는 업무용 논리 Model ID만 사용하고 LiteLLM이 실제 120B 또는 20B 모델로 연결한다. 이렇게 하면 HelpNow의 변경 불가능한 Model ID를 유지하면서 Backend 모델을 교체할 수 있다.

### 0.24 Primary, Fallback, Retry

| 용어 | 의미 | 현재 구성 |
|---|---|---|
| Primary | 정상 상황에서 먼저 호출하는 주 모델 | GPT-OSS 120B |
| Fallback | Primary 호출 실패 시 대신 호출하는 모델 | GPT-OSS 20B |
| Retry | 같은 대상에 다시 요청 | 현재 `num_retries:0` |

```text
정상: LiteLLM → 120B Service → 120B vLLM
장애: LiteLLM → 20B Service → 20B vLLM
```

Fallback은 Service가 자동으로 수행하지 않는다. 현재 모델 간 Fallback 판단과 새 요청 생성은 LiteLLM이 담당한다.

### 0.25 Data Path와 Control Path

| 구분 | 포함되는 흐름 | Prompt가 지나가는가 |
|---|---|:---:|
| Data Path | 사용자 → Envoy → Smoke/HelpNow → LiteLLM → Predictor Service → vLLM | O |
| Control Path | YAML → Kubernetes API → KServe Controller → Deployment·Service·Pod 관리 | X |

KServe Controller는 Control Path에 있으며, 사용자의 Prompt와 모델 응답은 Data Path를 통해서만 이동한다.

### 0.26 최종 암기용 구조

```text
[외부 진입]
사용자 → L4 → Envoy

[테스트 호출자]
Smoke Service → Smoke Pod

[LLM Gateway]
LiteLLM Service → LiteLLM Pod

[모델 고정 입구]
KServe Predictor Service

[실제 추론]
vLLM Pod → GPU

[옆에서 관리]
KServe Controller → Predictor Deployment·Service·Pod 생성/복구
```

## 1. Deployment · InferenceService · LLMInferenceService 비교

### 1.1 핵심 관계

세 리소스는 모두 직접 추론하지 않는다. 실제 추론은 최종 Pod 안에서 실행되는 vLLM 등의 모델 서버가 수행한다.

```text
Deployment
  └─ ReplicaSet → Pod → vLLM

InferenceService
  └─ KServe Controller
       ├─ Deployment → ReplicaSet → Pod → vLLM
       └─ Service

LLMInferenceService
  └─ LLMISVC Controller
       ├─ Deployment 또는 LeaderWorkerSet → Pod → vLLM
       ├─ Gateway / HTTPRoute
       └─ LLM Scheduler
```

### 1.2 차이점

| 구분 | Kubernetes Deployment | KServe InferenceService | KServe LLMInferenceService |
|---|---|---|---|
| 리소스 종류 | Kubernetes 기본 리소스 | KServe CRD | KServe LLM 전용 CRD |
| `kind` | `Deployment` | `InferenceService` | `LLMInferenceService` |
| API 버전 | `apps/v1` | `serving.kserve.io/v1beta1` | `serving.kserve.io/v1alpha1` |
| 핵심 목적 | 일반 컨테이너 실행·복구 | 모델 추론 서비스 배포 | 대규모 LLM 전문 서빙 |
| 주요 대상 | 웹, API, 배치, vLLM 등 모든 앱 | 전통 ML 및 일반 LLM | 생성형 LLM |
| 모델 개념 인식 | 인식하지 않음 | 모델·런타임·스토리지 개념 인식 | 모델·병렬화·LLM 라우팅까지 인식 |
| 주요 하위 리소스 | ReplicaSet, Pod | Deployment, ReplicaSet, Pod, Service 등 | Deployment 또는 LeaderWorkerSet, Pod, Gateway, HTTPRoute, Scheduler 등 |
| Pod 자동복구 | 가능 | 가능 | 가능 |
| Service 자동생성 | 불가능, 별도 YAML 필요 | KServe가 생성 | 컨트롤러가 생성·연결 |
| 외부 라우팅 | 별도 Service/Ingress 필요 | Ingress 또는 Gateway 연계 | Gateway API 중심 |
| 모델 다운로드 | 직접 구현 | `storageUri`, Storage Initializer 또는 직접 마운트 | `spec.model.uri` 등 LLM 모델 필드 제공 |
| 단일 노드 LLM | 가능 | 가능 | 가능 |
| 멀티노드 LLM | 직접 구성 | 직접 구성이 많이 필요 | LeaderWorkerSet 기반 지원 |
| Tensor Parallel | 컨테이너 인자로 직접 설정 | vLLM 인자로 직접 설정 | `spec.parallelism` 중심 구성 가능 |
| Prefill/Decode 분리 | 직접 개발 | 기본 기능 아님 | 전용 지원 |
| KV-cache 기반 라우팅 | 없음 | 기본 기능 아님 | 전용 Scheduler로 지원 |
| LoRA 구성 | 직접 구현 | 컨테이너 인자로 구현 | 전용 모델 구성 지원 |
| 구성 복잡도 | 구조는 단순하지만 수동 설정이 많음 | 중간 | 가장 복잡하고 의존성이 많음 |
| 적합한 상황 | 완전한 수동 제어 | 일반적인 모델 서빙 | 대규모·분산 LLM ServingOps |

### 1.3 공통 기능

| 공통 기능 | Deployment | InferenceService | LLMInferenceService |
|---|:---:|:---:|:---:|
| YAML 선언형 관리 | O | O | O |
| Kubernetes API/etcd에 상태 저장 | O | O | O |
| 목표 Replica 유지 | O | O | O |
| Pod 장애 시 재생성 | O | O | O |
| 컨테이너 이미지 지정 | O | O | O |
| CPU·메모리·GPU 지정 | O | O | O |
| 환경변수·Secret 사용 | O | O | O |
| Volume·PVC·HostPath 사용 | O | O | O |
| Readiness/Liveness Probe | O | O | O |
| Rolling Update | O | 하위 Deployment 이용 | 하위 Workload 이용 |
| 자동확장 | HPA 별도 연결 | KServe가 연계 가능 | LLM용 확장 및 스케줄링 |
| 안정적인 Service 주소 | 별도 생성 필요 | 자동 생성 | 자동 생성 및 Gateway 연계 |
| 추론 API 제공 | 컨테이너가 담당 | 모델 서버가 담당 | vLLM 등 LLM 서버가 담당 |

### 1.4 실험 환경


| 확인 항목 | 현재 상태 |
|---|---|
| KServe Controller | `v0.19.0` |
| InferenceService CRD | 설치됨 |
| LLMInferenceService CRD | 설치되지 않음 |
| 모델 실행 방식 | InferenceService Standard Mode |
| 실제 추론 엔진 | vLLM |
| 모델 간 라우팅 및 Fallback | LiteLLM |

  - KServe Controller Pod: 현재 GPU 노드에 있지만 GPU는 사용하지 않음
  - vLLM Predictor Pod: GPU 노드에서 실행
  - Service·InferenceService·EndpointSlice: 특정 노드가 아닌 클러스터 객체
(Kubernetes API에 저장된 설정·상태 정보)


현재 120B·20B 서빙 구조는 다음과 같다.

```text
InferenceService
  → KServe가 Deployment와 Service 생성
  → Deployment가 목표 Replica에 따라 Pod 유지
  → Pod 안에서 vLLM 실행
  → LiteLLM이 120B Primary와 20B Fallback 사이를 라우팅
```

### 1.5 적용 판단

현재 목적에는 `InferenceService Standard Mode + LiteLLM` 구성이 적합하다.

- `InferenceService`는 120B와 20B 각각의 vLLM Pod 생성·유지·복구를 담당한다.
- `LiteLLM`은 HelpNow가 사용하는 논리 Model ID와 고정 Endpoint를 제공하고, 120B 장애 시 20B로 모델 간 Fallback을 수행한다.
- `LLMInferenceService`는 LLM이라는 이유만으로 반드시 필요한 구성은 아니다.
- 멀티노드 추론, Prefill/Decode 분리, KV-cache 또는 Prefix-aware 라우팅, 세밀한 GPU 스케줄링이 필요할 때 `LLMInferenceService` 도입을 검토한다.

LLMInferenceService 내부 Scheduler와 LiteLLM은 역할이 다르다.

| 구성요소 | 주요 역할 |
|---|---|
| LLMInferenceService Scheduler | 동일 LLM 서비스 내부의 Pod·GPU·KV-cache 최적화 |
| LiteLLM | 120B에서 20B로 전환하는 모델 간 Fallback, 논리 Model ID, 통합 API Gateway |


## 2. KServe · LiteLLM · vLLM 유기적 연결 구조


![KServe LiteLLM vLLM 유기적 연결 구조](./diagrams/KServe_LiteLLM_vLLM_Flow_20260804.png)


## 3. HelpNow 연계 KServe 기반 LLM ServingOps 목표 구조

기존 HelpNow 구상도의 파란색 장표 형식을 기준으로, KServe 기반 전환 이후의 실제 요청 경로와 제어 경로를 분리하여 나타낸다.

![HelpNow KServe LiteLLM vLLM 파란색 연계 구조](./diagrams/HelpNow_KServe_LiteLLM_vLLM_Blue_Flow_20260804.png)

### 3.1 경로 구분

- 파란색 실선: `HelpNow → LiteLLM → KServe 관리 Service → vLLM` 요청 Data Path
- 초록색 실선: 선택된 vLLM의 응답 및 SSE 반환 경로
- 빨간색 실선: 120B Primary 오류 시 20B Fallback 경로
- 주황색 점선: KServe Controller의 Service·Deployment 생성, Readiness 감시 및 Pod 자동복구 경로
- KServe Controller는 추론 요청의 프록시가 아니며 제어와 상태 일치를 담당한다.


## 4. 사용자·L4·Envoy부터 Smoke Test 기반 추론까지

사용자 호출이 외부 L4와 Envoy Gateway를 통과하여 Smoke Test App에 도달하고, 클러스터 내부에서 LiteLLM·KServe·vLLM으로 연결되는 목표 구조를 나타낸다.

![사용자 L4 Envoy Smoke LiteLLM KServe vLLM 전체 흐름](./diagrams/User_L4_Envoy_Smoke_LiteLLM_KServe_vLLM_Flow_20260804.png)

### 4.1 현실적인 요청 경로

```text
사용자 / HelpNow
  → L4 VIP :443
  → Envoy Gateway
  → NodePort :30085
  → Smoke Test Service :8080
  → Smoke API Pod :8080
  → LiteLLM Service :4000
  → KServe Predictor Service :80
  → Ready vLLM Pod :8000
```


- L4와 Envoy Gateway는 사용자가 제공한 기존 구상도를 기준으로 표시했다.
- Smoke Test App 이후의 Namespace, Service, ClusterIP 및 Port는 2026-08-04 클러스터 조회 결과를 반영했다.
- KServe Controller는 요청 경로에 포함하지 않고 InferenceService 기반 생성·감시·복구 제어 경로로 분리했다.
- LiteLLM이 120B Primary 오류를 감지하면 동일한 논리 Model ID 요청을 20B KServe Service로 Fallback한다.
- 일반 OpenAI 호환 응답은 KServe Service, LiteLLM, Smoke App, Envoy/L4의 역방향으로 반환된다. 단, 현재 `/smoke-run-full`은 전체 JSON 응답을 수집하는 테스트 API이며 SSE는 별도 검증 대상이다.

### 4.3 전환 전 확인사항

현재 Smoke Test Deployment의 `VLLM_BASE_URL`은 기존 수동 vLLM Service를 직접 바라보는 값으로 원복되어 있다. 목표 구조를 영구 적용하려면 임시 `kubectl` 변경이 아니라 GitOps 원본 YAML에서 해당 값을 LiteLLM Service로 변경해야 한다.

```text
http://litellm-proxy.slm-gateway.svc.cluster.local:4000/v1
```


## 5. 호출 경로별 내부 인터페이스와 장표 해설


### 5.2 포트 표기의 의미

장표의 `31080 → 8080 → 4000 → 80 → 8000`은 하나의 TCP 연결이나 단순한 연속 포트 포워딩을 의미하지 않는다. 구간에 따라 Kubernetes가 패킷 목적지를 바꾸기도 하고, 애플리케이션이 앞 요청을 처리한 후 다음 시스템으로 새로운 HTTP 연결을 만들기도 한다.

| 포트 종류 | 의미 | 현재 구성 예시 |
|---|---|---|
| Listener Port | 애플리케이션 프로세스가 실제로 요청을 기다리는 포트 | Smoke `8080`, LiteLLM `4000`, vLLM `8000` |
| Service Port | Kubernetes 내부에서 안정적으로 공개하는 대표 포트 | LiteLLM `4000`, KServe Predictor `80` |
| Target Port | Service가 선택한 Pod에서 실제로 전달할 포트 | Smoke `8080`, LiteLLM `4000`, vLLM `8000` |
| NodePort | 클러스터 외부에서 Node를 통해 Service로 진입하는 포트 | Smoke `31080` |

Kubernetes Service는 `selector`로 Pod를 선택하고 EndpointSlice에 등록된 Ready Pod IP와 Target Port로 트래픽을 전달한다. Service는 모델 추론이나 JSON 해석을 수행하지 않는다.

### 5.3 전체 연결 순서

```text
사용자 또는 HelpNow
  │ HTTPS :443
  ▼
L4 VIP :443
  │ TCP/TLS 전달
  ▼
Envoy Gateway
  │ TLS 종료 및 Host/Path 라우팅
  ▼
Kubernetes NodePort :31080
  │ Service 변환
  ▼
Smoke Service :8080
  │ selector → EndpointSlice
  ▼
Smoke API Pod :8080
  │ 새로운 HTTP 요청 생성
  ▼
LiteLLM Service :4000
  │ selector → LiteLLM Pod :4000
  ▼
LiteLLM Gateway / Router
  │ 새로운 HTTP 요청 생성
  ▼
KServe Predictor Service :80
  │ selector → EndpointSlice
  ▼
Ready vLLM Pod :8000
  │ GPU 모델 추론
  ▼
OpenAI 호환 응답 반환
```

EndpointSlice는 Service가 요청을 전달할 Ready Pod의 IP와 포트 목록. Pod가 재생성돼 IP가 바뀌면 자동 갱신.

### 5.4 구간별 수신 인터페이스와 전달 내용

| 순서 | 수신 구성요소 | 듣는 주소·포트 | 받는 프로토콜·데이터 | 내부 처리 | 다음 목적지 |
|---:|---|---|---|---|---|
| 1 | L4 VIP | `VIP:443` | TCP/TLS 세션 | 대상 Envoy로 연결 분배 | Envoy Listener |
| 2 | Envoy Gateway | 기존 설계의 Listener | HTTPS 또는 L4가 전달한 TLS | TLS 종료, Host/Path 기반 라우팅 | Kubernetes `NodeIP:30085` |
| 3 | Kubernetes NodePort | 각 Node의 `:30085` | Envoy가 전달한 HTTP 요청 | Smoke Service의 `port:8080`으로 전달 | Smoke Service |
| 4 | Smoke Service | `10.43.104.157:8080` | HTTP | `app=slm-smoke-cicd-lab` selector로 Ready Endpoint 선택 | Smoke Pod `10.42.0.177:8080` |
| 5 | Smoke API | Pod `:8080` | `POST /smoke-run-full` JSON | 모델 목록과 Chat 호출을 실행하고 검사 결과 생성 | LiteLLM Service `:4000` |
| 6 | LiteLLM Service | `10.43.31.210:4000` | OpenAI 호환 HTTP | Ready LiteLLM Pod로 전달 | LiteLLM Pod `:4000` |
| 7 | LiteLLM Router | Pod `:4000` | `/v1/models`, `/v1/chat/completions`, Bearer 인증, JSON | 논리 Model ID 확인, Primary 선택, 오류 시 Fallback | 120B 또는 20B Predictor Service `:80` |
| 8 | KServe Predictor Service | 120B `10.43.130.252:80`, 20B `10.43.97.82:80` | OpenAI 호환 HTTP | selector와 EndpointSlice로 Ready vLLM Pod 선택 | vLLM Pod `:8000` |
| 9 | vLLM | Pod `:8000` | `/v1/models`, `/v1/chat/completions`, JSON | 토크나이징, GPU 추론, OpenAI 호환 응답 생성 | 호출한 LiteLLM 연결로 응답 |

L4와 Envoy의 실제 Listener IP·Port는 현재 Kubernetes API에서 확인되는 리소스가 아니므로 사용자 제공 구상도를 기준으로 기술했다. Smoke Test App 이후의 ClusterIP·NodePort·Pod Port는 2026-08-04 클러스터 조회 결과다.

### 5.5 Smoke Test App이 듣고 받는 것

Smoke API 프로세스는 Pod의 `8080` 포트에서 HTTP 요청을 기다린다. 장표에서 사용한 대표 테스트 Endpoint는 다음과 같다.

```http
POST /smoke-run-full
Content-Type: application/json
```

요청 예시는 다음과 같다.

```json
{
  "model": "helpnow-reasoning-v1",
  "features": ["models", "chat"],
  "temperature": 0,
  "max_tokens": 256
}
```

Smoke App은 이 요청을 그대로 vLLM에 전달하지 않는다. `features`를 해석한 후 LiteLLM을 대상으로 다음 두 호출을 새로 생성한다.

```text
GET  http://litellm-proxy.slm-gateway.svc.cluster.local:4000/v1/models
POST http://litellm-proxy.slm-gateway.svc.cluster.local:4000/v1/chat/completions
```

Chat 요청 본문은 다음 형태다.

```json
{
  "model": "helpnow-reasoning-v1",
  "messages": [
    {
      "role": "user",
      "content": "Smoke Test 요청"
    }
  ],
  "temperature": 0,
  "max_tokens": 256
}
```

Smoke App은 `VLLM_API_KEY` Secret 값으로 `Authorization: Bearer ...` 헤더를 만들고, 설정된 Base URL에 HTTP 요청을 보낸다. 이 동작은 `app-repo/app/main.py`의 `request_vllm()`과 `smoke_run_full()`에서 수행한다.

### 5.6 LiteLLM Proxy `:4000`이 듣고 받는 것

LiteLLM의 Kubernetes Service와 Pod는 `4000` 포트에서 OpenAI 호환 API 요청을 받는다.

```text
Smoke App
  → HTTP POST
  → litellm-proxy.slm-gateway.svc.cluster.local:4000
  → /v1/chat/completions
```

LiteLLM은 요청의 논리 Model ID `helpnow-reasoning-v1`을 `model_list`에서 조회한다. 현재 설정은 이 논리 ID를 120B KServe Service에 연결한다.

```text
논리 Model ID: helpnow-reasoning-v1
  → provider: hosted_vllm/openai/gpt-oss-120b
  → api_base: http://gpt-oss-120b-predictor.slm-gpu.svc.cluster.local/v1
```

이 주소에는 Port가 생략되어 있으므로 HTTP 기본 포트 `80`을 사용한다. LiteLLM은 앞에서 받은 TCP 연결을 KServe Service까지 그대로 연장하는 것이 아니라, 설정된 `api_base`로 별도의 HTTP 요청을 생성한다.

120B 요청에서 예외가 발생하면 다음 설정에 따라 20B 그룹으로 새로운 요청을 생성한다.

```text
helpnow-reasoning-v1
  → helpnow-reasoning-fallback
  → gpt-oss-20b-predictor:80
```

### 5.7 Predictor Service `:80`이 듣고 받는 것

`gpt-oss-120b-predictor`와 `gpt-oss-20b-predictor`는 KServe가 생성한 Kubernetes Service다. `predictor`는 추론 역할을 의미하는 KServe 구성요소 이름이며 별도의 추론 프로그램 이름이 아니다.

```text
gpt-oss-120b-predictor:80
  → selector: app=isvc.gpt-oss-120b-predictor
  → EndpointSlice의 Ready Pod IP
  → vLLM Pod:8000
```

```text
gpt-oss-20b-predictor:80
  → selector: app=isvc.gpt-oss-20b-predictor
  → EndpointSlice의 Ready Pod IP
  → vLLM Pod:8000
```

Service는 HTTP 본문의 `model`, `messages` 또는 토큰을 해석하지 않는다. 안정적인 DNS와 ClusterIP를 제공하고 Ready Endpoint로 연결을 전달하는 역할만 한다.

### 5.8 vLLM `:8000`이 듣고 받는 것

각 vLLM 프로세스는 `0.0.0.0:8000`에서 OpenAI 호환 API

| 모델 | vLLM이 인식하는 served model name | 주요 수신 Endpoint |
|---|---|---|
| GPT-OSS 120B | `openai/gpt-oss-120b` | `/v1/models`, `/v1/chat/completions`, `/health` |
| GPT-OSS 20B | `openai/gpt-oss-20b` | `/v1/models`, `/v1/chat/completions`, `/health` |



### 5.10 KServe Control Plane

KServe Controller는 `:80` 또는 `:8000` 추론 요청을 받지 않는다. Kubernetes API에서 `InferenceService` 객체를 감시하고 목표 상태가 실제 상태와 일치하도록 하위 리소스를 관리한다.

```text
InferenceService YAML
  → Kubernetes API/etcd
  → KServe Controller가 watch/reconcile
  → Deployment · ReplicaSet · Service 생성
  → readinessProbe /health:8000 확인
  → Ready EndpointSlice 등록
```

120B Pod를 삭제해도 `minReplicas:1`, `maxReplicas:1`이라는 목표 상태와 Deployment의 `replicas:1`이 남아 있으므로 새 Pod가 생성된다. Controller는 Prompt, Model ID, Chat Completion 결과를 보지 않으며 모델 요청의 Data Path에도 들어가지 않는다.

### 5.11 장표

![사용자 L4 Envoy Smoke LiteLLM KServe vLLM 전체 흐름](./diagrams/User_L4_Envoy_Smoke_LiteLLM_KServe_vLLM_Flow_20260804.png)

| 장표 요소 | 의미 |
|---|---|
| 1번 사용자/HelpNow | 외부 호출의 시작점과 논리 Model ID |
| 2번 L4·Envoy | 외부 VIP, TLS 종료, Host/Path 라우팅 |
| 3번 Smoke Test App | HelpNow 모델 호출을 재현하고 결과를 검사하는 테스트 애플리케이션 |
| 4번 LiteLLM | 고정 내부 Endpoint, 인증, 논리 Model ID, 120B/20B 선택 |
| 5번 KServe Service→vLLM | 안정적인 Predictor Service와 실제 GPU 추론 Pod |
| 파란색 실선 | 정상 요청 Data Path |
| 초록색 실선 | 응답이 호출자에게 돌아오는 역방향 경로 |
| 빨간색 실선 | 120B 호출 예외 발생 시 20B로 새 요청을 만드는 Fallback 경로 |
| 주황색 점선 | KServe Controller의 생성·감시·복구 Control Path |
| Kubernetes Cluster 경계 | NodePort 이후 Smoke·LiteLLM·KServe·vLLM이 배치되는 영역 |
| 하단 실제 확인값 | 현재 클러스터에서 조회한 Service IP와 Port |
| 하단 전환 전 필수 | 임시 변경이 아닌 GitOps 원본 YAML 수정 필요사항 |




```text
현재
VLLM_BASE_URL=http://vllm-gpt-oss-120b-svc.slm-gpu.svc.cluster.local:8011/v1
VLLM_MODEL=openai/gpt-oss-120b

목표
VLLM_BASE_URL=http://litellm-proxy.slm-gateway.svc.cluster.local:4000/v1
VLLM_MODEL=helpnow-reasoning-v1
```
