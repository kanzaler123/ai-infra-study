"""Correctness test suite for mcp-protocol Kata."""

from __future__ import annotations

import importlib
import json
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
MinimalMCPClient = MOD.MinimalMCPClient
MinimalMCPServer = MOD.MinimalMCPServer


class TestMinimalMCP(unittest.TestCase):
    def test_initialize_handshake_list_and_call_tool(self):
        server = MinimalMCPServer()
        server.register_tool(
            "zeta_tool",
            "Zeta tool",
            {"type": "object", "properties": {}},
            lambda _: "z",
        )
        server.register_tool(
            "kv_bytes",
            "Compute single-token KV bytes",
            {"type": "object", "properties": {"layers": {"type": "integer"}}},
            lambda args: 2 * args["layers"] * 8 * 128 * 2,
        )
        client = MinimalMCPClient(server.handle_line)

        init = client.initialize("unit-test-host")
        self.assertIn("tools", init["capabilities"])
        self.assertTrue(server.initialized)

        tools = client.request("tools/list")["tools"]
        self.assertEqual([t["name"] for t in tools], ["kv_bytes", "zeta_tool"])

        res = client.request("tools/call", {"name": "kv_bytes", "arguments": {"layers": 32}})
        self.assertFalse(res["isError"])
        self.assertEqual(res["content"][0]["text"], "131072")

    def test_tool_business_exception_returns_is_error_true(self):
        server = MinimalMCPServer()
        server.register_tool(
            "safe_div",
            "Divide a by b",
            {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}}},
            lambda args: args["a"] / args["b"],
        )
        client = MinimalMCPClient(server.handle_line)
        res = client.request("tools/call", {"name": "safe_div", "arguments": {"a": 10, "b": 0}})
        self.assertTrue(res["isError"])
        self.assertIn("ZeroDivisionError", res["content"][0]["text"])

    def test_unknown_tool_and_unknown_method_return_jsonrpc_errors(self):
        server = MinimalMCPServer()
        client = MinimalMCPClient(server.handle_line)
        with self.assertRaises(RuntimeError) as ctx1:
            client.request("tools/call", {"name": "nonexistent", "arguments": {}})
        self.assertIn("-32602", str(ctx1.exception))

        with self.assertRaises(RuntimeError) as ctx2:
            client.request("resources/nonexistent")
        self.assertIn("-32601", str(ctx2.exception))

    def test_malformed_json_and_notification_silence(self):
        server = MinimalMCPServer()
        parse_err = json.loads(server.handle_line("{bad json"))
        self.assertEqual(parse_err["error"]["code"], -32700)

        notif_reply = server.handle_line(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIsNone(notif_reply)
        self.assertTrue(server.initialized)

    def test_client_detects_stdout_pollution(self):
        def polluted_transport(_wire: str) -> str:
            return 'DEBUG server ready\n{"jsonrpc":"2.0","id":1,"result":{}}'

        client = MinimalMCPClient(polluted_transport)
        with self.assertRaises(RuntimeError) as ctx:
            client.request("tools/list")
        self.assertNotIsInstance(ctx.exception, NotImplementedError)
        self.assertIn("non-JSON", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
