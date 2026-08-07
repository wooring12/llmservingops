from __future__ import annotations

import base64
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable
from uuid import uuid4

import httpx
from fastapi import FastAPI
from pydantic import BaseModel, Field


APP_VERSION = os.getenv("APP_VERSION", "0.1.1")
BUILD_REVISION = os.getenv("BUILD_REVISION", "local")
BUILD_MESSAGE = os.getenv("BUILD_MESSAGE", "local build")
DEPLOYMENT_MARKER = "smoke-run-full-only"
DEFAULT_IMAGE_PATH = Path(__file__).resolve().parent / "assets" / "mermaid-flowchart.png"
DEFAULT_IMAGE_BASE64 = base64.b64encode(DEFAULT_IMAGE_PATH.read_bytes()).decode("ascii")
PROBE_FEATURES = ("models", "chat", "completions", "embeddings", "multimodal_chat")
FEATURE_NAMES = {
    "models": "모델 목록 조회",
    "chat": "채팅 응답",
    "completions": "텍스트 완성",
    "embeddings": "임베딩 생성",
    "multimodal_chat": "이미지·텍스트 응답",
}
STATUS_SUCCESS = "성공"
STATUS_FAILURE = "실패"
STATUS_UNSUPPORTED = "지원 안 함"
UNSUPPORTED_STATUS_CODES = {404, 405, 501}
UNSUPPORTED_MARKERS = (
    "not supported",
    "does not support",
    "unsupported",
    "not implemented",
    "only supports",
    "not an embedding model",
    "does not have an embedding",
    "does not support image",
    "at most 0 image(s) may be provided",
    "does not support generation",
)


class Settings(BaseModel):
    vllm_api_key: str = Field(default_factory=lambda: os.getenv("VLLM_API_KEY", ""))
    request_timeout_seconds: float = Field(
        default_factory=lambda: float(os.getenv("REQUEST_TIMEOUT_SECONDS", "180"))
    )
    result_dir: Path = Field(default_factory=lambda: Path(os.getenv("RESULT_DIR", "/app/results")))


settings = Settings()
settings.result_dir.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="SLM Smoke Test API",
    version=APP_VERSION,
    description="KServe가 관리하는 vLLM OpenAI-compatible API의 전체 기능을 종합 검증합니다.",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


class FullSmokeRunRequest(BaseModel):
    vllm_base_url: str = Field(
        ...,
        min_length=1,
        examples=["http://gpt-oss-120b-predictor.slm-gpu.svc.cluster.local/v1"],
        description="검사할 KServe Predictor Service의 vLLM API 기본 주소",
    )
    model: str = Field(
        ...,
        min_length=1,
        examples=["openai/gpt-oss-120b"],
        description="대상 vLLM의 served Model ID",
    )
    chat_prompt: str = "정상 동작 여부를 한 문장으로 답변해 주세요."
    completion_prompt: str = "정상 동작 여부:"
    embedding_input: str | list[str] = "폐쇄망 SLM 서빙환경 스모크 테스트"
    multimodal_prompt: str = (
        "이 흐름도의 시작 단계와 마지막에 연결되는 세 가지 선택지를 한 문장으로 설명해 주세요."
    )
    image_url: str | None = None
    image_base64: str = DEFAULT_IMAGE_BASE64
    image_mime_type: str = "image/png"
    temperature: float = 0
    max_tokens: int = 256
    save_result: bool = True


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def target_base_url(vllm_base_url: str) -> str:
    return vllm_base_url.rstrip("/")


def vllm_url(endpoint: str, vllm_base_url: str) -> str:
    base = target_base_url(vllm_base_url)
    normalized_endpoint = endpoint.strip().lstrip("/")
    if normalized_endpoint.startswith("v1/"):
        normalized_endpoint = normalized_endpoint[3:]
    if base.endswith("/v1"):
        return f"{base}/{normalized_endpoint}"
    return f"{base}/v1/{normalized_endpoint}"


def auth_headers() -> dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if settings.vllm_api_key:
        headers["Authorization"] = f"Bearer {settings.vllm_api_key}"
    return headers


def save_json(prefix: str, payload: dict[str, Any]) -> str:
    filename = f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}.json"
    path = settings.result_dir / filename
    payload["result_path"] = str(path)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(path)


def parse_response(response: httpx.Response) -> Any:
    try:
        return response.json()
    except ValueError:
        return {"text": response.text}


def response_content(raw: dict[str, Any]) -> str:
    try:
        return raw["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        return ""


def completion_text(raw: dict[str, Any]) -> str:
    try:
        return raw["choices"][0]["text"] or ""
    except (KeyError, IndexError, TypeError):
        return ""


def embedding_dimension(raw: dict[str, Any]) -> int:
    try:
        return len(raw["data"][0]["embedding"])
    except (KeyError, IndexError, TypeError):
        return 0


def model_ids(raw: dict[str, Any]) -> list[str]:
    try:
        return [item["id"] for item in raw["data"] if "id" in item]
    except (KeyError, TypeError):
        return []


def image_url_payload(request: FullSmokeRunRequest) -> dict[str, str]:
    if request.image_url:
        return {"url": request.image_url}
    return {"url": f"data:{request.image_mime_type};base64,{request.image_base64}"}


async def request_vllm(
    method: str,
    endpoint: str,
    vllm_base_url: str,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    normalized_method = method.upper()
    url = vllm_url(endpoint, vllm_base_url)
    started = time.perf_counter()

    async with httpx.AsyncClient(timeout=settings.request_timeout_seconds) as client:
        if normalized_method == "GET":
            response = await client.get(url, headers=auth_headers())
        else:
            response = await client.request(normalized_method, url, headers=auth_headers(), json=payload)

    raw = parse_response(response)
    return {
        "success": response.is_success,
        "status_code": response.status_code,
        "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
        "method": normalized_method,
        "url": url,
        "request": payload,
        "response": raw,
    }


async def call_vllm_models(request: FullSmokeRunRequest) -> dict[str, Any]:
    result = await request_vllm("GET", "models", request.vllm_base_url)
    result["model_ids"] = model_ids(result["response"]) if isinstance(result["response"], dict) else []
    result["success"] = bool(result["success"] and request.model in result["model_ids"])
    return result


async def call_vllm_chat(request: FullSmokeRunRequest) -> dict[str, Any]:
    payload = {
        "model": request.model,
        "messages": [{"role": "user", "content": request.chat_prompt}],
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
    }
    result = await request_vllm("POST", "chat/completions", request.vllm_base_url, payload)
    result["content"] = response_content(result["response"]) if isinstance(result["response"], dict) else ""
    result["success"] = bool(result["success"] and result["content"])
    return result


async def call_vllm_completion(request: FullSmokeRunRequest) -> dict[str, Any]:
    payload = {
        "model": request.model,
        "prompt": request.completion_prompt,
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
    }
    result = await request_vllm("POST", "completions", request.vllm_base_url, payload)
    result["content"] = completion_text(result["response"]) if isinstance(result["response"], dict) else ""
    result["success"] = bool(result["success"] and result["content"])
    return result


async def call_vllm_embedding(request: FullSmokeRunRequest) -> dict[str, Any]:
    payload = {"model": request.model, "input": request.embedding_input}
    result = await request_vllm("POST", "embeddings", request.vllm_base_url, payload)
    result["embedding_dimension"] = (
        embedding_dimension(result["response"]) if isinstance(result["response"], dict) else 0
    )
    result["success"] = bool(result["success"] and result["embedding_dimension"] > 0)
    return result


async def call_vllm_multimodal_chat(request: FullSmokeRunRequest) -> dict[str, Any]:
    payload = {
        "model": request.model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": request.multimodal_prompt},
                    {"type": "image_url", "image_url": image_url_payload(request)},
                ],
            }
        ],
        "temperature": request.temperature,
        "max_tokens": request.max_tokens,
    }
    result = await request_vllm("POST", "chat/completions", request.vllm_base_url, payload)
    result["content"] = response_content(result["response"]) if isinstance(result["response"], dict) else ""
    result["success"] = bool(result["success"] and result["content"])
    return result


def compact_error(result: dict[str, Any]) -> str | None:
    if result.get("success"):
        return None
    if result.get("error"):
        return str(result["error"])[:1000]

    raw = result.get("response")
    if isinstance(raw, dict):
        error = raw.get("error", raw)
        if isinstance(error, dict):
            message = error.get("message") or error.get("detail") or error
        else:
            message = error
        return json.dumps(message, ensure_ascii=False)[:1000]
    if raw is not None:
        return str(raw)[:1000]
    return "응답은 수신했지만 기대한 결과 형식이 아님"


def classify_status(feature: str, result: dict[str, Any]) -> str:
    if result.get("success"):
        return STATUS_SUCCESS
    if feature == "models":
        return STATUS_FAILURE

    status_code = result.get("status_code")
    error_text = (compact_error(result) or "").lower()
    if status_code in UNSUPPORTED_STATUS_CODES:
        return STATUS_UNSUPPORTED
    if status_code in {400, 422} and any(marker in error_text for marker in UNSUPPORTED_MARKERS):
        return STATUS_UNSUPPORTED
    return STATUS_FAILURE


def result_message(feature: str, status: str, result: dict[str, Any]) -> str:
    feature_name = FEATURE_NAMES[feature]
    http_status = result.get("status_code")
    http_note = f" HTTP 상태 코드: {http_status}." if http_status is not None else ""

    if status == STATUS_SUCCESS:
        return f"{feature_name} 검사에 성공했습니다.{http_note}"
    if status == STATUS_UNSUPPORTED:
        return f"대상 모델이 {feature_name} 기능을 지원하지 않습니다.{http_note}"
    if http_status is None:
        return f"{feature_name} 검사에 실패했습니다. 서버에서 HTTP 상태 코드를 받지 못했습니다."
    return f"{feature_name} 검사에 실패했습니다.{http_note}"


def normalize_check(feature: str, result: dict[str, Any]) -> dict[str, Any]:
    status = classify_status(feature, result)
    output: dict[str, Any] = {}
    if feature == "models":
        output["model_ids"] = result.get("model_ids", [])
    elif feature in {"chat", "completions", "multimodal_chat"}:
        output["content"] = result.get("content", "")
    elif feature == "embeddings":
        output["embedding_dimension"] = result.get("embedding_dimension", 0)

    return {
        "feature": feature,
        "feature_name": FEATURE_NAMES[feature],
        "status": status,
        "message": result_message(feature, status, result),
        "method": result.get("method"),
        "url": result.get("url"),
        "http_status": result.get("status_code"),
        "elapsed_ms": result.get("elapsed_ms"),
        "output": output,
        "error": compact_error(result),
    }


async def capture_probe(feature: str, operation: Awaitable[dict[str, Any]]) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        return await operation
    except Exception as exc:
        return {
            "success": False,
            "status_code": None,
            "elapsed_ms": round((time.perf_counter() - started) * 1000, 2),
            "method": None,
            "url": None,
            "error": f"{type(exc).__name__}: {exc}",
            "feature": feature,
        }


def summarize(checks: list[dict[str, Any]]) -> dict[str, Any]:
    statuses = (STATUS_SUCCESS, STATUS_FAILURE, STATUS_UNSUPPORTED)
    counts = {status: sum(check["status"] == status for check in checks) for status in statuses}
    passed_features = [check["feature"] for check in checks if check["status"] == STATUS_SUCCESS]
    failed_features = [check["feature"] for check in checks if check["status"] == STATUS_FAILURE]
    unsupported_features = [
        check["feature"] for check in checks if check["status"] == STATUS_UNSUPPORTED
    ]
    inference_passed = any(feature in passed_features for feature in PROBE_FEATURES if feature != "models")
    overall_success = "models" in passed_features and inference_passed and not failed_features

    if overall_success and unsupported_features:
        overall_status = "성공(일부 기능 지원 안 함)"
    elif overall_success:
        overall_status = STATUS_SUCCESS
    elif passed_features:
        overall_status = "일부 성공"
    else:
        overall_status = STATUS_FAILURE

    count_values = {
        "total": len(checks),
        "passed": counts[STATUS_SUCCESS],
        "failed": counts[STATUS_FAILURE],
        "unsupported": counts[STATUS_UNSUPPORTED],
    }

    return {
        "overall_success": overall_success,
        "overall_status": overall_status,
        "summary_message": (
            f"총 {count_values['total']}개 검사: 성공 {count_values['passed']}개, "
            f"실패 {count_values['failed']}개, 지원 안 함 {count_values['unsupported']}개"
        ),
        "counts": count_values,
        "passed_features": passed_features,
        "failed_features": failed_features,
        "unsupported_features": unsupported_features,
    }


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "slm-smoke-test-api",
        "version": APP_VERSION,
        "build_revision": BUILD_REVISION,
        "build_message": BUILD_MESSAGE,
        "deployment_marker": DEPLOYMENT_MARKER,
        "tested_at": utc_timestamp(),
    }


@app.post("/smoke-run-full")
async def smoke_run_full(request: FullSmokeRunRequest) -> dict[str, Any]:
    raw_results = [
        ("models", await capture_probe("models", call_vllm_models(request))),
        ("chat", await capture_probe("chat", call_vllm_chat(request))),
        ("completions", await capture_probe("completions", call_vllm_completion(request))),
        ("embeddings", await capture_probe("embeddings", call_vllm_embedding(request))),
        (
            "multimodal_chat",
            await capture_probe("multimodal_chat", call_vllm_multimodal_chat(request)),
        ),
    ]
    checks = [normalize_check(feature, raw_result) for feature, raw_result in raw_results]
    summary = summarize(checks)
    result: dict[str, Any] = {
        "tested_at": utc_timestamp(),
        "target": {
            "vllm_base_url": target_base_url(request.vllm_base_url),
            "model": request.model,
        },
        **summary,
        "checks": checks,
        "result_path": None,
    }
    if request.save_result:
        save_json("smoke_run_full", result)
    return result
