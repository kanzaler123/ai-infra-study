"""Stage 0A · testing-debugging 自动化单元测试。"""

from __future__ import annotations

import importlib
import io
import json
import logging
import os
import traceback
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestTestingDebugging(unittest.TestCase):
    def test_redact_secrets_masks_all_patterns_and_is_idempotent(self) -> None:
        raw = (
            "POST /v1/chat?api_key=my_secret_999&model=qwen "
            "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig "
            "fallback=sk-proj-AbCdEf1234567890 token=tok_xyz789"
        )
        masked = mod.redact_secrets(raw)
        self.assertNotIn("my_secret_999", masked)
        self.assertNotIn("eyJhbGciOiJIUzI1NiJ9", masked)
        self.assertNotIn("sk-proj-AbCdEf1234567890", masked)
        self.assertNotIn("tok_xyz789", masked)
        self.assertIn("api_key=[REDACTED]", masked)
        self.assertIn("Bearer [REDACTED]", masked)
        self.assertIn("token=[REDACTED]", masked)
        self.assertIn("model=qwen", masked)
        # 幂等性：再次脱敏结果不变
        self.assertEqual(mod.redact_secrets(masked), masked)

        safe = "INFO latency_ms=14.2 tokens=256 status=200"
        self.assertEqual(mod.redact_secrets(safe), safe)

    def test_json_log_formatter_emits_redacted_jsonl_with_metadata(self) -> None:
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(mod.JsonLogFormatter())

        logger = logging.getLogger("test.stage0a.jsonfmt")
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        logger.handlers = [handler]

        logger.info("Sending key sk-live-9988776655", extra={"request_id": "req-abc"})
        try:
            _ = 1 / 0
        except ZeroDivisionError:
            logger.error("Compute failed for Bearer supersecret_token_123", exc_info=True, extra={"request_id": "req-err"})

        lines = stream.getvalue().strip().splitlines()
        self.assertEqual(len(lines), 2)

        first = json.loads(lines[0])
        self.assertEqual(first["level"], "INFO")
        self.assertEqual(first["logger"], "test.stage0a.jsonfmt")
        self.assertEqual(first["request_id"], "req-abc")
        self.assertNotIn("sk-live-9988776655", first["message"])
        self.assertIn("[REDACTED]", first["message"])
        self.assertNotIn("error_type", first)
        self.assertIn("T", first["ts"])

        second = json.loads(lines[1])
        self.assertEqual(second["level"], "ERROR")
        self.assertEqual(second["request_id"], "req-err")
        self.assertEqual(second["error_type"], "ZeroDivisionError")
        self.assertNotIn("supersecret_token_123", second["message"])

    def test_parse_traceback_summary_extracts_frames_and_root_cause(self) -> None:
        def level_two() -> None:
            raise KeyError("missing_model")

        def level_one() -> None:
            level_two()

        captured = ""
        try:
            level_one()
        except KeyError:
            captured = traceback.format_exc()

        summary = mod.parse_traceback_summary(captured)
        self.assertEqual(summary["exception_type"], "KeyError")
        self.assertIn("missing_model", summary["exception_message"])
        func_names = [f["function"] for f in summary["frames"]]
        self.assertIn("level_one", func_names)
        self.assertEqual(summary["root_frame"]["function"], "level_two")
        self.assertIsInstance(summary["root_frame"]["line"], int)

        with self.assertRaises(ValueError):
            mod.parse_traceback_summary("   ")

    def test_fetch_and_parse_json_with_dependency_injection(self) -> None:
        # 正常 dict 响应
        res = mod.fetch_and_parse_json(lambda u: f'{{"url": "{u}", "ok": true}}', "https://local/health")
        self.assertEqual(res, {"url": "https://local/health", "ok": True})

        # 非法 JSON 与非 dict JSON（列表）应抛 ValueError
        with self.assertRaises(ValueError):
            mod.fetch_and_parse_json(lambda _: "<html>502</html>", "https://local/api")
        with self.assertRaises(ValueError):
            mod.fetch_and_parse_json(lambda _: "[1, 2, 3]", "https://local/api")
        with self.assertRaises(ValueError):
            mod.fetch_and_parse_json(lambda _: "{}", "   ")

        # 上游网络异常必须原样向外传播，不能被静默吞掉
        def broken_network(_: str) -> str:
            raise TimeoutError("upstream timed out")

        with self.assertRaises(TimeoutError):
            mod.fetch_and_parse_json(broken_network, "https://local/timeout")

    def test_end_to_end_observable_error_pipeline(self) -> None:
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(mod.JsonLogFormatter())
        logger = logging.getLogger("test.stage0a.e2e")
        logger.setLevel(logging.INFO)
        logger.propagate = False
        logger.handlers = [handler]

        tb_text = ""
        try:
            mod.fetch_and_parse_json(lambda _: "not-json", "https://api.test/v1?api_key=topsecret123")
        except ValueError:
            tb_text = traceback.format_exc()
            logger.error("Request failed for url https://api.test/v1?api_key=topsecret123", exc_info=True)

        log_obj = json.loads(stream.getvalue().strip())
        self.assertEqual(log_obj["error_type"], "ValueError")
        self.assertNotIn("topsecret123", log_obj["message"])
        tb_summary = mod.parse_traceback_summary(tb_text)
        self.assertEqual(tb_summary["exception_type"], "ValueError")
        self.assertIsNotNone(tb_summary["root_frame"])


if __name__ == "__main__":
    unittest.main()
