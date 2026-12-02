"""Stage 0A · http-json-api 自动化单元测试。"""

from __future__ import annotations

import importlib
import json
import os
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestHttpJsonApi(unittest.TestCase):
    def test_parse_http_response_valid_and_malformed(self) -> None:
        raw = (
            b"HTTP/1.1 429 Too Many Requests\r\n"
            b"Content-Type: application/json; charset=utf-8\r\n"
            b"Retry-After: 3\r\n"
            b"Date: Wed, 02 Dec 2026 08:00:00 GMT\r\n"
            b"\r\n"
            b'{"error":"rate_limit"}'
        )
        parsed = mod.parse_http_response(raw)
        self.assertEqual(parsed["version"], "HTTP/1.1")
        self.assertEqual(parsed["status_code"], 429)
        self.assertEqual(parsed["reason"], "Too Many Requests")
        self.assertEqual(parsed["headers"]["retry-after"], "3")
        self.assertEqual(parsed["headers"]["date"], "Wed, 02 Dec 2026 08:00:00 GMT")
        self.assertEqual(parsed["body"], b'{"error":"rate_limit"}')

        with self.assertRaises(ValueError):
            mod.parse_http_response(b"HTTP/1.1 200 OK\r\nNo-Separator")
        with self.assertRaises(ValueError):
            mod.parse_http_response(b"NOT_HTTP 200 OK\r\n\r\n")

    def test_build_chat_request_validation_and_utf8_payload(self) -> None:
        headers, body = mod.build_chat_request(
            "qwen2.5-7b",
            [{"role": "user", "content": "你好 AI Infra"}],
            api_key="sk-test-123",
            stream=True,
            temperature=0.3,
        )
        self.assertEqual(headers["Authorization"], "Bearer sk-test-123")
        self.assertEqual(headers["Content-Type"], "application/json")
        decoded = json.loads(body.decode("utf-8"))
        self.assertEqual(decoded["model"], "qwen2.5-7b")
        self.assertTrue(decoded["stream"])
        self.assertEqual(decoded["temperature"], 0.3)
        self.assertNotIn("max_tokens", decoded)
        self.assertEqual(decoded["messages"][0]["content"], "你好 AI Infra")

        with self.assertRaises(ValueError):
            mod.build_chat_request("", [{"role": "user", "content": "hi"}], api_key="sk-1")
        with self.assertRaises(ValueError):
            mod.build_chat_request("m", [{"role": "hacker", "content": "hi"}], api_key="sk-1")
        with self.assertRaises(ValueError):
            mod.build_chat_request("m", [{"role": "user", "content": "hi"}], api_key="   ")

    def test_parse_sse_stream_handles_arbitrary_tcp_splits_and_done(self) -> None:
        full_stream = (
            ": keep-alive heartbeat\r\n\r\n"
            "event: message\r\n"
            'data: {"delta": "你"}\r\n\r\n'
            'data: {"delta":\n'
            'data: "好"}\n\n'
            "data: [DONE]\n\n"
            'data: {"delta": "SHOULD_BE_IGNORED"}\n\n'
        )
        # 模拟极其恶劣的 5 字符随机网络拆包（切碎 JSON 与 \r\n\r\n）
        tiny_chunks = [full_stream[i : i + 5] for i in range(0, len(full_stream), 5)]
        events = mod.parse_sse_stream(tiny_chunks)
        self.assertEqual(events, [{"delta": "你"}, {"delta": "好"}])

    def test_classify_http_retry_status_and_retry_after(self) -> None:
        self.assertEqual(mod.classify_http_retry(200), (False, 0.0))
        self.assertEqual(mod.classify_http_retry(400), (False, 0.0))
        self.assertEqual(mod.classify_http_retry(401), (False, 0.0))
        self.assertEqual(mod.classify_http_retry(404), (False, 0.0))

        # 429 优先使用 Retry-After（大小写不敏感）
        self.assertEqual(mod.classify_http_retry(429, {"RETRY-AFTER": "3.5"}, attempt=1), (True, 3.5))
        # Retry-After 超过 max_delay_s 时按上限截断
        self.assertEqual(mod.classify_http_retry(429, {"Retry-After": "120"}, max_delay_s=10.0), (True, 10.0))
        # 503 无 Retry-After 走指数退避
        self.assertEqual(mod.classify_http_retry(503, None, attempt=1, base_delay_s=0.5), (True, 0.5))
        self.assertEqual(mod.classify_http_retry(503, None, attempt=3, base_delay_s=0.5), (True, 2.0))

    def test_loopback_http_sse_roundtrip(self) -> None:
        # 先构造请求（在 exercise.py 下会立刻触发 NotImplementedError，不启动任何端口）
        headers, body = mod.build_chat_request(
            "local-echo",
            [{"role": "user", "content": "ping"}],
            api_key="sk-local",
            stream=True,
        )

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args) -> None:
                pass

            def do_POST(self) -> None:
                auth = self.headers.get("Authorization")
                length = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(length).decode("utf-8"))
                self.send_response(200 if auth == "Bearer sk-local" else 401)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for part in [data["model"], ":", data["messages"][0]["content"]]:
                    self.wfile.write(f'data: {{"tok":"{part}"}}\n\n'.encode("utf-8"))
                self.wfile.write(b"data: [DONE]\n\n")

        server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            url = f"http://127.0.0.1:{server.server_address[1]}/v1/chat/completions"
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=5) as resp:
                raw_text = resp.read().decode("utf-8")
            events = mod.parse_sse_stream([raw_text[:11], raw_text[11:25], raw_text[25:]])
            self.assertEqual("".join(e["tok"] for e in events), "local-echo:ping")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
