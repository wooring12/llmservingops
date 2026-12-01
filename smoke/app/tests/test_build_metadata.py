import base64
import asyncio
import unittest
from contextlib import ExitStack
from unittest.mock import AsyncMock, patch

from pydantic import ValidationError

from app.main import (
    APP_VERSION,
    BUILD_MESSAGE,
    BUILD_REVISION,
    DEFAULT_IMAGE_BASE64,
    FullSmokeRunRequest,
    app,
    health,
    smoke_run_full,
)


class BuildMetadataTest(unittest.TestCase):
    def test_health_exposes_pipeline_revision(self):
        result = health()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["version"], APP_VERSION)
        self.assertEqual(result["build_revision"], BUILD_REVISION)
        self.assertEqual(result["build_message"], BUILD_MESSAGE)
        self.assertEqual(result["deployment_marker"], "smoke-run-full-only")

    def test_only_two_application_routes_are_exposed(self):
        routes = {
            (route.path, frozenset(route.methods or []))
            for route in app.routes
            if hasattr(route, "methods")
        }
        self.assertEqual(
            routes,
            {
                ("/health", frozenset({"GET"})),
                ("/smoke-run-full", frozenset({"POST"})),
            },
        )

    def test_target_service_address_and_model_are_required(self):
        with self.assertRaises(ValidationError):
            FullSmokeRunRequest()
        with self.assertRaises(ValidationError):
            FullSmokeRunRequest(vllm_base_url="http://model-service/v1")

    def test_default_commands_include_vlm_image(self):
        request = FullSmokeRunRequest(
            vllm_base_url="http://model-service/v1",
            model="example-model",
        )
        self.assertEqual(request.max_tokens, 256)
        self.assertTrue(request.chat_prompt)
        self.assertTrue(request.embedding_input)
        self.assertEqual(request.image_base64, DEFAULT_IMAGE_BASE64)
        self.assertTrue(base64.b64decode(request.image_base64).startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertIn("흐름도", request.multimodal_prompt)


class FullSmokeRunTest(unittest.TestCase):
    @staticmethod
    def _success_result(**extra):
        return {
            "success": True,
            "status_code": 200,
            "elapsed_ms": 10.0,
            "method": "POST",
            "url": "http://model-service/v1/test",
            "response": {},
            **extra,
        }

    @staticmethod
    def _unsupported_result(message):
        return {
            "success": False,
            "status_code": 400,
            "elapsed_ms": 5.0,
            "method": "POST",
            "url": "http://model-service/v1/test",
            "response": {"error": {"message": message}},
        }

    def test_full_run_calls_every_probe_and_normalizes_results(self):
        request = FullSmokeRunRequest(
            vllm_base_url="http://model-service/v1",
            model="example-model",
            save_result=False,
        )
        with ExitStack() as stack:
            models_mock = stack.enter_context(
                patch(
                "app.main.call_vllm_models",
                new=AsyncMock(
                    return_value=self._success_result(
                        method="GET",
                        model_ids=["example-model"],
                    )
                ),
                )
            )
            chat_mock = stack.enter_context(
                patch(
                    "app.main.call_vllm_chat",
                    new=AsyncMock(return_value=self._success_result(content="chat ok")),
                )
            )
            completions_mock = stack.enter_context(
                patch(
                    "app.main.call_vllm_completion",
                    new=AsyncMock(
                        return_value=self._unsupported_result("This model does not support generation")
                    ),
                )
            )
            embeddings_mock = stack.enter_context(
                patch(
                    "app.main.call_vllm_embedding",
                    new=AsyncMock(return_value=self._success_result(embedding_dimension=16)),
                )
            )
            multimodal_mock = stack.enter_context(
                patch(
                    "app.main.call_vllm_multimodal_chat",
                    new=AsyncMock(
                        return_value=self._unsupported_result(
                            "At most 0 image(s) may be provided in one prompt. (parameter=image)"
                        )
                    ),
                )
            )
            result = asyncio.run(smoke_run_full(request))

        for probe_mock in (models_mock, chat_mock, completions_mock, embeddings_mock, multimodal_mock):
            probe_mock.assert_awaited_once_with(request)
        self.assertTrue(result["overall_success"])
        self.assertEqual(result["overall_status"], "성공(일부 기능 지원 안 함)")
        self.assertEqual(result["summary_message"], "총 5개 검사: 성공 3개, 실패 0개, 지원 안 함 2개")
        self.assertEqual(result["counts"], {"total": 5, "passed": 3, "failed": 0, "unsupported": 2})
        self.assertEqual(
            [check["feature"] for check in result["checks"]],
            ["models", "chat", "completions", "embeddings", "multimodal_chat"],
        )
        self.assertEqual(result["checks"][0]["status"], "성공")
        self.assertEqual(result["checks"][0]["feature_name"], "모델 목록 조회")
        self.assertIn("성공했습니다", result["checks"][0]["message"])
        self.assertEqual(result["checks"][2]["status"], "지원 안 함")
        self.assertIn("지원하지 않습니다", result["checks"][2]["message"])

    def test_network_failure_is_preserved_while_remaining_probes_continue(self):
        request = FullSmokeRunRequest(
            vllm_base_url="http://model-service/v1",
            model="example-model",
            save_result=False,
        )
        unsupported = self._unsupported_result("unsupported feature")
        with ExitStack() as stack:
            stack.enter_context(
                patch(
                    "app.main.call_vllm_models",
                    new=AsyncMock(
                        return_value=self._success_result(method="GET", model_ids=["example-model"])
                    ),
                )
            )
            stack.enter_context(
                patch(
                    "app.main.call_vllm_chat",
                    new=AsyncMock(side_effect=RuntimeError("connection refused")),
                )
            )
            stack.enter_context(
                patch("app.main.call_vllm_completion", new=AsyncMock(return_value=unsupported))
            )
            stack.enter_context(
                patch("app.main.call_vllm_embedding", new=AsyncMock(return_value=unsupported))
            )
            stack.enter_context(
                patch("app.main.call_vllm_multimodal_chat", new=AsyncMock(return_value=unsupported))
            )
            result = asyncio.run(smoke_run_full(request))

        self.assertFalse(result["overall_success"])
        self.assertEqual(result["overall_status"], "일부 성공")
        self.assertEqual(result["counts"], {"total": 5, "passed": 1, "failed": 1, "unsupported": 3})
        chat_check = next(check for check in result["checks"] if check["feature"] == "chat")
        self.assertEqual(chat_check["status"], "실패")
        self.assertIn("HTTP 상태 코드를 받지 못했습니다", chat_check["message"])
        self.assertIn("connection refused", chat_check["error"])


if __name__ == "__main__":
    unittest.main()
