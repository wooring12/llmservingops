# LiteLLM·KServe·vLLM Fallback 실험 히스토리

- 실험일: 2026-08-04
- 실험 목적: Smoke Test App이 HelpNow 역할을 수행하고, LiteLLM을 통해 KServe 120B를 호출하다가 장애 시 KServe 20B로 fallback되는지 확인
- 최종 결과: 성공

## 1. LiteLLM 이미지 확보

- 공식 GHCR 이미지 digest 지정
  - `ghcr.io/berriai/litellm@sha256:af806882b7a6ced41658db5b6a7e98ed7b9b51d03b935e0417bf1c8552d688af`
- 초기 문제
  - 이미지 주소 변수에 줄바꿈이 들어가 `invalid reference format` 발생
  - 인증되지 않은 GHCR 요청에서 `denied` 발생
  - 원본 이미지가 없어서 `docker tag`, `docker push`도 연속 실패
- 이미지 주소를 한 줄로 다시 지정하고 이미지 확보
- 내부 Harbor용 태그 생성
  - `127.0.0.1:18091/slm/litellm:main-stable-20260803`
- 내부 Harbor 로그인 후 이미지 push
- 최종 내부 Harbor digest 확인
  - `127.0.0.1:18091/slm/litellm@sha256:e8b253fda975eff5410776a02a4493827cbb63121be4b8343902a845120f29ef`
- 로컬 Image ID 확인
  - `sha256:3774a774af9527ea84069092830d1e12e3499a817e734d7ff4557292e624e4e7`

## 2. LiteLLM 설치

- Namespace 생성
  - `slm-gateway`
- 생성 자원
  - ConfigMap: `litellm-config-*`
  - Secret: `litellm-secrets`
  - Deployment: `litellm-proxy`
  - Service: `litellm-proxy:4000`
- 초기 문제
  - 비공개 Harbor 인증이 없어 `ImagePullBackOff` 발생
  - 메시지: `authorization failed: no basic auth credentials`
- 해결
  - `slm-gateway`에 `harbor-registry` pull Secret 생성
  - Deployment의 `imagePullSecrets`에서 참조
- 결과
  - LiteLLM Pod `1/1 Running`
  - ClusterIP: `10.43.31.210:4000`
  - 내부 DNS: `litellm-proxy.slm-gateway.svc.cluster.local:4000`
  - `/v1/models`, Chat Completions, SSE `[DONE]` 확인

## 3. KServe 설치 준비

- 사용자 로컬 Helm 설치
  - Helm `v3.21.3`
  - 경로: `/data4/slm-tools/bin/helm`
- cert-manager 설치
  - 버전: `v1.21.1`
  - controller, cainjector, webhook 모두 Ready
- KServe 설치 파일 확보
  - 버전: `v0.19.0`
  - 경로: `/data4/slm-serving-platform-20260803/20-kserve/vendor/v0.19.0`
- 설치 방식
  - Standard Deployment Mode
  - KServe core controller만 설치
  - `LLMInferenceService`, Knative, Istio, Gateway API는 이번 실험에서 제외
  - 외부 Ingress 없이 Kubernetes 내부 Service DNS 사용
- 결과
  - KServe CRD 6개 설치
  - `kserve-controller-manager` Ready
  - webhook Certificate Ready

## 4. KServe 생명주기 Smoke 실험

- 실험 Namespace 생성
  - `kserve-lab`
- Python HTTP 서버 기반 `InferenceService` 생성
  - 이름: `kserve-lifecycle-smoke`
  - GPU 사용 없음
- KServe가 자동 생성한 자원 확인
  - Deployment
  - ReplicaSet
  - Pod
  - ClusterIP Service
- Service 호출
  - `curl -i 10.43.210.191`
  - 결과: `HTTP/1.0 200 OK`
- Pod를 수동 삭제
- 결과
  - Deployment가 새로운 Pod 자동 생성
  - Service는 유지
  - KServe/Deployment 기반 자동복구 구조 확인

## 5. 기존 수동 120B 상태 확인

- 기존 Pod
  - `vllm-gpt-oss-120b`
  - 단독 수동 Pod
  - `ownerReferences: null`
- 기존 GPU 상태
  - GPU 0에서 약 73GB 사용
  - Pod의 `resources`는 비어 있어 Kubernetes가 GPU 사용을 인식하지 못함
- 문제점
  - KServe GPU Pod를 바로 생성하면 GPU 0이 중복 배정될 위험 존재
- 조치
  - 기존 Pod 설정을 롤백 YAML로 저장
  - 파일: `20-kserve/rollback/vllm-gpt-oss-120b-manual.yaml`
  - 기존 수동 120B Pod 삭제
  - GPU 0 메모리가 약 16MiB로 내려간 것을 확인

## 6. KServe 관리형 vLLM 모델 2개 생성

- 120B InferenceService
  - 파일: `20-kserve/models/gpt-oss-120b-isvc.yaml`
  - 모델 경로: `/data4/202520153huggingface/models/openai__gpt-oss-120b-complete`
  - 모델 크기: 약 61GB
  - served model: `openai/gpt-oss-120b`
  - GPU 요청/제한: `nvidia.com/gpu: 1`
- 20B InferenceService
  - 파일: `20-kserve/models/gpt-oss-20b-isvc.yaml`
  - 모델 경로: `/data4/202520153huggingface/models/openai__gpt-oss-20b-complete`
  - 모델 크기: 약 13GB
  - served model: `openai/gpt-oss-20b`
  - GPU 요청/제한: `nvidia.com/gpu: 1`
- 공통 vLLM 이미지
  - `127.0.0.1:18091/slm/rocky98-vllm@sha256:f4339d80c9951b66c4e8372d23eef1688ad3d791ebb5fdc8acb89ee901df30ff`
- 결과
  - 120B: GPU 0 배정, `1/1 Running`
  - 20B: 물리 GPU 2 배정, `1/1 Running`
  - 두 Pod 모두 재시작 0회
  - 두 InferenceService 모두 `READY=True`
- 내부 Service DNS
  - 120B: `gpt-oss-120b-predictor.slm-gpu.svc.cluster.local:80`
  - 20B: `gpt-oss-20b-predictor.slm-gpu.svc.cluster.local:80`
- 직접 검증
  - `/v1/models` 성공
  - 120B Chat 응답: `KServe 120B OK`
  - 20B Chat 응답: `KServe 20B OK`
  - 두 모델 모두 SSE chunk 및 `[DONE]` 확인

## 7. LiteLLM Primary/Fallback 구성

- 설정 파일
  - `10-litellm/config.yaml`
- 논리 모델 ID
  - HelpNow 역할 요청: `helpnow-reasoning-v1`
- Primary
  - model group: `helpnow-reasoning-v1`
  - backend: KServe 120B
  - model ID: `kserve-gpt-oss-120b`
- Fallback
  - model group: `helpnow-reasoning-fallback`
  - backend: KServe 20B
  - model ID: `kserve-gpt-oss-20b`
- 라우팅 설정
  - `helpnow-reasoning-v1 → helpnow-reasoning-fallback`
  - 장애 실험을 빠르게 확인하기 위해 `num_retries: 0`
- 적용
  - `kubectl apply -k /data4/slm-serving-platform-20260803/10-litellm`
- 결과
  - 새 ConfigMap hash 생성
  - LiteLLM Deployment rollout 성공
  - `/v1/models`에서 두 model group 확인

## 8. 정상 상태 Primary 호출 확인

- LiteLLM에 `helpnow-reasoning-v1` 요청
- 응답 내용
  - `PRIMARY OK`
- LiteLLM 응답 헤더
  - `x-litellm-model-id: kserve-gpt-oss-120b`
  - `x-litellm-model-api-base: http://gpt-oss-120b-predictor.slm-gpu.svc.cluster.local/v1`
  - `x-litellm-attempted-retries: 0`
  - `x-litellm-attempted-fallbacks: 0`
- 결론
  - 정상 상태에서 120B가 Primary로 선택됨

## 9. Smoke Test App 연결

- 사용한 앱
  - Service: `slm-smoke-cicd-lab`
  - NodePort: `30085`
  - 버전: `0.4.2-cicd-lab`
  - 빌드 revision: `e0cbce09b1df5d801d72095fac5eba28a0a78a7d`
  - 이미지 digest: `sha256:fb3f011ce01a21e6f63c94b481cb1ead551fcc3769c9e13fee1f4ad0ce8eeb88`
- 초기 문제
  - Smoke App Deployment는 기존 수동 vLLM Service를 직접 호출하도록 설정됨
  - Deployment patch 후 Argo CD가 Git 선언의 기존 `VLLM_BASE_URL`, `VLLM_MODEL` 값으로 복원
- 해결
  - LiteLLM 인증키는 `smoke-litellm-auth` Secret으로 주입
  - 요청 JSON의 `vllm_base_url`로 LiteLLM 주소를 요청 단위 지정
  - Argo CD와 기존 Deployment 기본값을 변경하지 않고 실험
- 정상 상태 Smoke 결과
  - `/v1/models` 성공
  - Chat 성공
  - 응답: `SMOKE PRIMARY OK`
  - `overall_success: true`

## 10. 120B 장애 및 20B Fallback 실험

- 장애 발생 명령
  - `kubectl -n slm-gpu delete pod -l app=isvc.gpt-oss-120b-predictor`
- 삭제된 Pod
  - `gpt-oss-120b-predictor-59d8bb5689-dcj8l`
- 같은 Smoke App 요청을 같은 논리 모델 ID로 재호출
  - 요청 model: `helpnow-reasoning-v1`
- 결과
  - HTTP 200
  - `overall_success: true`
  - 실제 응답 model: `openai/gpt-oss-20b`
  - 응답 내용: `SMOKE FALLBACK OK`
  - 응답 시간: 약 1.319초
- LiteLLM 헤더 확인
  - `x-litellm-model-id: kserve-gpt-oss-20b`
  - `x-litellm-model-api-base: http://gpt-oss-20b-predictor.slm-gpu.svc.cluster.local/v1`
  - `x-litellm-attempted-retries: 0`
  - `x-litellm-attempted-fallbacks: 1`
- 결론
  - 120B 장애 중에도 Smoke App의 엔드포인트와 논리 모델 ID는 변경되지 않음
  - LiteLLM이 20B로 자동 fallback하여 요청 성공

## 11. KServe 자동복구 및 Primary 복귀

- 120B Pod 삭제 후 KServe/Deployment가 새 Pod 자동 생성
- 새 Pod
  - `gpt-oss-120b-predictor-59d8bb5689-78zjt`
  - 새 Pod IP: `10.42.0.178`
- 모델 재적재 중
  - 새 Pod는 먼저 `0/1 Running`
  - 이 시간에는 LiteLLM이 계속 20B로 fallback
- 재적재 완료
  - 새 120B Pod `1/1 Running`
  - InferenceService `READY=True`
- 복구 후 LiteLLM 재호출
  - `x-litellm-model-id: kserve-gpt-oss-120b`
  - `x-litellm-model-api-base: http://gpt-oss-120b-predictor.slm-gpu.svc.cluster.local/v1`
  - `x-litellm-attempted-fallbacks: 0`
- 결론
  - 120B 복구 후 Primary 라우팅으로 자동 복귀

## 12. 최종 결론

- 전체 실험 성공
- 정상 상태
  - Smoke App → LiteLLM → KServe 120B
- 120B 장애 상태
  - Smoke App → LiteLLM → KServe 20B
- 120B 복구 상태
  - Smoke App → LiteLLM → KServe 120B
- Pod를 수동 삭제해도 다시 생성되는 이유
  - InferenceService가 `minReplicas: 1`을 선언
  - KServe가 Deployment 생성
  - Deployment/ReplicaSet이 실제 Pod 수를 1개로 유지
- Pod만 삭제
  - 장애로 판단하고 자동 재생성
- InferenceService 자체 삭제
  - 목표 상태가 없어지므로 자동복구하지 않음
- 제한 사항
  - 120B와 20B가 동시에 장애이면 fallback 불가
  - 단일 노드 전체 장애이면 대체 실행 노드가 없어 복구 불가
  - 현재 Smoke App은 SSE 중계를 지원하지 않아 SSE는 LiteLLM/vLLM 직접 호출로 검증

## 13. 주요 파일

- LiteLLM 설정: `10-litellm/config.yaml`
- 120B KServe YAML: `20-kserve/models/gpt-oss-120b-isvc.yaml`
- 20B KServe YAML: `20-kserve/models/gpt-oss-20b-isvc.yaml`
- 수동 120B 롤백 YAML: `20-kserve/rollback/vllm-gpt-oss-120b-manual.yaml`
- Primary 요청 JSON: `90-tests/helpnow-primary-request.json`
- Smoke Primary 요청: `90-tests/smoke-helpnow-request.json`
- Smoke Fallback 요청: `90-tests/smoke-helpnow-fallback-request.json`
- Smoke App patch: `90-tests/smoke-app-litellm-patch.yaml`
