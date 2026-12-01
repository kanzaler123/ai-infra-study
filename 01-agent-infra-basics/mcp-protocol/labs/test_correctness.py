import unittest

from starter import MinimalMCPClient, MinimalMCPServer


class TestMinimalMCP(unittest.TestCase):
    def test_initialize_list_and_call_tool(self):
        server = MinimalMCPServer()
        server.register_tool(
            "kv_bytes",
            "Compute single-token KV bytes",
            {"type": "object", "properties": {"layers": {"type": "integer"}}},
            lambda args: 2 * args["layers"] * 8 * 128 * 2,
        )
        client = MinimalMCPClient(server.handle_line)

        init = client.request("initialize", {"clientInfo": {"name": "test"}})
        self.assertIn("tools", init["capabilities"])

        tools = client.request("tools/list")["tools"]
        self.assertEqual([t["name"] for t in tools], ["kv_bytes"])

        res = client.request("tools/call", {"name": "kv_bytes", "arguments": {"layers": 32}})
        self.assertEqual(res["content"][0]["text"], "131072")

    def test_unknown_tool_returns_jsonrpc_error(self):
        server = MinimalMCPServer()
        client = MinimalMCPClient(server.handle_line)
        with self.assertRaises(RuntimeError):
            client.request("tools/call", {"name": "nonexistent", "arguments": {}})


if __name__ == "__main__":
    unittest.main()
