# PROD 롤백

## 롤백 조건

- readiness 또는 liveness 반복 실패
- 주요 API 기능 실패
- 오류율ㆍ지연시간 기준 초과
- 보안 취약점 또는 승인되지 않은 구성 발견
- vLLM 연동 실패

## 1. 현재 상태 기록

```bash
kubectl get deployment,pod,svc,endpointslice -n airnd-prod -o wide
```

롤백 전 Kubernetes 상태를 기록함.

```bash
kubectl get deployment slm-smoke-test-api -n airnd-prod -o jsonpath='{.spec.template.spec.containers[0].image}{"\n"}'
```

문제가 발생한 이미지 Digest를 기록함.

## 2. GitOps 변경 되돌리기

```bash
git log --oneline -- 02_gitops_repo/overlays/airnd-prod
```

정상 운영했던 이전 PROD GitOps commit을 찾음.

```bash
git revert <문제-승격-commit>
```

문제 commit을 삭제하지 않고 반대 변경을 새 commit으로 기록함.

```bash
git push origin main
```

롤백 상태를 GitLab GitOps 저장소에 반영함.

## 3. PROD 재동기화

```bash
argocd app sync airnd-prod
```

승인된 롤백 commit을 Kubernetes에 반영함.

```bash
argocd app wait airnd-prod --sync --health --timeout 600
```

이전 상태가 정상 복구될 때까지 기다림.

```bash
kubectl rollout status deployment/slm-smoke-test-api -n airnd-prod --timeout=600s
```

이전 Digest Pod의 배포 완료를 확인함.

## 4. 복구 검증

- `/health` HTTP 200
- 실제 이미지가 이전 Digest와 일치
- Ready EndpointSlice 존재
- vLLM 모델 목록 조회 성공
- 모델 유형별 핵심 Smoke 성공
- 오류율과 응답시간 정상화

롤백 사유, 시작ㆍ종료 시각, 문제 Digest, 복구 Digest, 승인자, 후속조치를 결과서에 기록함.
