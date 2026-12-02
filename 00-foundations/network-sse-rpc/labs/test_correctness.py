import importlib
import json
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
SSEParser = mod.SSEParser
encode_jsonrpc_request = mod.encode_jsonrpc_request
encode_jsonrpc_notification = mod.encode_jsonrpc_notification
decode_jsonrpc_message = mod.decode_jsonrpc_message
JsonRpcResponseRouter = mod.JsonRpcResponseRouter


class TestSseAndJsonRpc(unittest.TestCase):
    def test_sse_split_chunks_crlf_and_multiline_data(self):
        parser = SSEParser()
        # Includes comment frame, mid-field split, split "\r" + "\n", double leading space, multiline data
        chunks = [
            ": keep-alive\r\n\r\nevent: token\r",
            "\nid: 1\r\nda",
            'ta: {"delta":"Hel"}\r\n\r\ndata: line1\ndata:  indented\n\n',
        ]
        events = []
        for ch in chunks:
            events.extend(parser.feed(ch))

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].event, "token")
        self.assertEqual(events[0].event_id, "1")
        self.assertEqual(events[0].data, '{"delta":"Hel"}')
        self.assertEqual(events[1].event, "message")
        # Single space stripped after ':', second space preserved!
        self.assertEqual(events[1].data, "line1\n indented")

    def test_sse_handles_tiny_tcp_fragments_and_done_sentinel(self):
        wire = (
            'data: {"t":1}\n\n'
            ': ping\n\n'
            'data: {"t":2}\n\n'
            'data: [DONE]\n\n'
        )
        parser = SSEParser()
        events = []
        for i in range(0, len(wire), 3):
            events.extend(parser.feed(wire[i : i + 3]))

        self.assertEqual([e.data for e in events], ['{"t":1}', '{"t":2}', "[DONE]"])

    def test_jsonrpc_request_notification_and_validation(self):
        req_wire = encode_jsonrpc_request(7, "tools/call", {"name": "calc", "arguments": {"x": 1}})
        self.assertTrue(req_wire.endswith("\n"))
        parsed = decode_jsonrpc_message(req_wire)
        self.assertEqual(parsed["id"], 7)
        self.assertEqual(parsed["method"], "tools/call")

        notif_wire = encode_jsonrpc_notification("notifications/initialized", {"client": "demo"})
        self.assertTrue(notif_wire.endswith("\n"))
        notif = decode_jsonrpc_message(notif_wire)
        self.assertNotIn("id", notif)
        self.assertEqual(notif["method"], "notifications/initialized")

        with self.assertRaises(ValueError):
            decode_jsonrpc_message('{"jsonrpc":"1.0","id":1}')
        with self.assertRaises(ValueError):
            decode_jsonrpc_message('{"jsonrpc":"2.0","id":1,"result":1,"error":{"code":-32603,"message":"x"}}')
        with self.assertRaises(ValueError):
            decode_jsonrpc_message("{broken json")

    def test_jsonrpc_out_of_order_id_routing(self):
        router = JsonRpcResponseRouter()
        for rid in (1, 2, 3):
            router.register(rid)

        frames = [
            json.dumps({"jsonrpc": "2.0", "method": "notifications/progress", "params": {"pct": 50}}),
            json.dumps({"jsonrpc": "2.0", "id": 3, "result": {"tool": "fast"}}),
            json.dumps({"jsonrpc": "2.0", "id": 99, "result": {"orphan": True}}),
            json.dumps({"jsonrpc": "2.0", "id": 1, "error": {"code": -32601, "message": "Method not found"}}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "result": {"tool": "slow"}}),
        ]
        kinds = [router.feed_line(line + "\n") for line in frames]
        self.assertEqual(kinds, ["notification", "response", "unknown_id", "response", "response"])
        self.assertEqual(router.pending_ids(), set())
        self.assertEqual(router.get_response(3)["result"], {"tool": "fast"})
        self.assertEqual(router.get_response(2)["result"], {"tool": "slow"})
        self.assertEqual(router.get_response(1)["error"]["code"], -32601)
        self.assertEqual(len(router.notifications), 1)
        self.assertEqual(len(router.unknown_responses), 1)


if __name__ == "__main__":
    unittest.main()
