# DEV 배포와 PROD 승격

## 1. 소스 변경

```bash
git status --short
```

커밋에 포함될 파일을 확인함.

```bash
git add app tests Dockerfile Jenkinsfile
```

검토된 앱ㆍ테스트ㆍ빌드 정의만 stage함.

```bash
git commit -m "feat: 변경 내용"
```

변경 목적이 드러나는 commit을 생성함.

```bash
git push origin main
```

GitLab에 변경을 전송하여 Jenkins 실행 조건을 만듦.

## 2. Jenkins 성공 확인

Jenkins 화면 또는 사내 실행 스크립트로 해당 Job을 시작함.

확인해야 할 결과:

```text
Checkout commit 일치
Unit Test 성공
Container Health 성공
Trivy 정책 통과
SBOMㆍTrivy JSON 생성
Harbor Push 성공
image_digest.txt 생성
DEV GitOps commit 성공
```

## 3. DEV Argo CD 확인

```bash
kubectl get application airnd-dev -n argocd
```

DEV Application이 `Synced`, `Healthy`인지 확인함.

```bash
kubectl rollout status deployment/slm-smoke-test-api -n airnd-dev --timeout=300s
```

새 Pod의 RollingUpdate 완료를 기다림.

```bash
kubectl get pod,svc,endpointslice -n airnd-dev -o wide
```

Ready Pod와 Service Endpoint를 확인함.

```bash
kubectl get deployment slm-smoke-test-api -n airnd-dev -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
```

실제 배포 이미지가 Harbor Digest인지 확인함.

## 4. DEV 기능 검증

```bash
kubectl port-forward -n airnd-dev svc/slm-smoke-test-api 18080:8080
```

관리 PC의 `127.0.0.1:18080`을 DEV Service로 임시 연결함.

별도 터미널:

```bash
curl -fsS http://127.0.0.1:18080/health | jq
```

앱 상태, 버전, build revision을 확인함.

```bash
curl -fsS http://127.0.0.1:18080/vllm/models | jq
```

Smoke API를 경유해 실제 vLLM 모델 목록을 확인함.

모델 유형에 맞는 `/chat`, 임베딩, 멀티모달 Smoke를 실행하고 원본 JSON을 증적으로 저장함.

## 5. PROD Harbor 승격

DEV에 배포된 Digest를 조회함.

```bash
DEV_IMAGE="$(kubectl get deployment slm-smoke-test-api -n airnd-dev -o jsonpath='{.spec.template.spec.containers[0].image}')"
```

검증된 DEV 이미지 전체 경로와 Digest를 변수에 저장함.

```bash
printf '%s\n' "$DEV_IMAGE"
```

승격할 불변 Digest를 작업자가 직접 확인함.

승인번호와 `$DEV_IMAGE`를 `Jenkinsfile.promote-prod` Job에 입력함.

승격 Job은 다음 작업을 수행함.

```text
DEV Harbor Artifact 조회
-> PROD Harbor Repository로 복제
-> Source/Destination Digest 동일성 확인
-> PROD GitOps 승격 branch 생성
```

Jenkins 산출물 `prod_image_digest.txt`와 `prod_gitops_branch.txt`를 확인함.

## 6. PROD GitOps 승인

Jenkins가 생성한 승격 branch에서 main 대상 Merge Request를 생성함.

```bash
git diff origin/main...<승격-branch> -- overlays/airnd-prod
```

PROD 변경이 승인된 PROD Harbor Digest 한 건인지 확인함.

PROD 변경은 보호 branch의 Merge Request로 운영ㆍ보안 승인을 받은 후 merge함.

## 7. PROD 수동 Sync와 확인

```bash
argocd app sync airnd-prod
```

승인 후 Argo CD CLI로 PROD 상태를 GitOps commit에 동기화함.

```bash
argocd app wait airnd-prod --sync --health --timeout 600
```

PROD가 `Synced`, `Healthy`가 될 때까지 기다림.

```bash
kubectl rollout status deployment/slm-smoke-test-api -n airnd-prod --timeout=600s
```

PROD RollingUpdate 완료를 확인함.

DEV와 같은 Smoke Test를 PROD에서 수행하고 안정화 기간 동안 로그ㆍ오류율ㆍ응답시간을 관찰함.
