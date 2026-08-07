# Jenkins가 --build-arg BASE_IMAGE=...로 다른 내부 Harbor 주소를 전달할 수 있게 함.
# FROM보다 앞에 선언한 ARG는 FROM의 이미지 주소를 동적으로 정할 때 사용함.
# 이 기반 이미지에는 Rocky Linux 9.8, Python, 앱 실행 패키지가 사전 설치되어 있음.
ARG BASE_IMAGE=127.0.0.1:18091/slm/cicd-lab-rocky-python-base:1.0

# 외부 다운로드 없이 내부 Harbor/Docker에 준비된 기반 이미지에서 앱 이미지를 시작함.
FROM ${BASE_IMAGE}

# ARG는 이미지 빌드 중 Jenkins가 전달하는 값임.
# BUILD_REVISION에는 Git commit SHA가 들어가며 실행 중 /health 응답으로 확인할 수 있음.
ARG APP_VERSION=0.1.1
ARG BUILD_REVISION=local
ARG BUILD_MESSAGE="local build"

# 빌드 인수를 컨테이너 실행 시에도 읽을 수 있는 환경변수로 고정함.
ENV APP_VERSION=${APP_VERSION} \
    BUILD_REVISION=${BUILD_REVISION} \
    BUILD_MESSAGE=${BUILD_MESSAGE}

# 이후 COPY, RUN, CMD가 기준으로 사용할 컨테이너 내부 작업 디렉터리임.
WORKDIR /app

# GitLab에서 checkout한 app 소스만 컨테이너의 /app/app에 복사함.
# tests와 Jenkinsfile은 실행 이미지에 넣지 않아 운영 이미지 범위를 줄임.
COPY app ./app

# Smoke Test 실행 결과 JSON을 저장할 컨테이너 내부 디렉터리를 생성함.
RUN mkdir -p /app/results

# 애플리케이션이 기본적으로 8080/TCP를 사용한다는 이미지 metadata임.
# EXPOSE만으로 Host/Kubernetes 포트가 열리지는 않으며 Service 또는 -p 설정이 별도로 필요함.
EXPOSE 8080

# 컨테이너가 시작되면 FastAPI 앱을 Uvicorn으로 실행함.
# PORT 환경변수가 없으면 8080을 사용하고, 0.0.0.0으로 컨테이너 외부 요청을 수신함.
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
