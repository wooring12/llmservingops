# 자원정책 예시

`resourcequota.example.yaml`의 수치는 예시이며 바로 운영에 적용하지 않음.

플랫폼팀과 다음 값을 확정한 후 DEV와 PROD 파일로 각각 분리해야 함.

- CPU request/limit 총량
- Memory request/limit 총량
- Pod, Service, PVC 개수
- GPU를 같은 Namespace에서 사용할 경우 `requests.nvidia.com/gpu`
- 스토리지 클래스와 PVC 용량

`harbor-only-validating-admission-policy.example.yaml`은 AIRND Namespace에서 내부 Harbor의 Digest 이미지 외 Pod 생성을 차단하는 클러스터 정책 예시임.

이 정책은 클러스터 범위 리소스이므로 AIRND가 직접 적용하지 않고 플랫폼ㆍ정보보호 검토 후 적용함. `harbor.internal`은 실제 Harbor 주소로 바꾸고 Kubernetes의 ValidatingAdmissionPolicy 지원 버전을 확인해야 함.
