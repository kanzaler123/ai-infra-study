import unittest

from starter import SSEParser, decode_jsonrpc_message, encode_jsonrpc_request


class TestSseAndJsonRpc(unittest.TestCase):
    def test_sse_handles_split_chunks_and_multiline_data(self):
        parser = SSEParser()
        chunks = [
            ": keep-alive\n\nevent: token\nid: 1\nda",
            "ta: {\"delta\":\"Hel\"}\n\ndata: line1\ndata: line2\n\n",
        ]
        events = []
        for ch in chunks:
            events.extend(parser.feed(ch))

        self.assertEqual(len(events), 2)
        self.assertEqual(events[0].event, "token")
        self.assertEqual(events[0].event_id, "1")
        self.assertEqual(events[0].data, '{"delta":"Hel"}')
        self.assertEqual(events[1].event, "message")
        self.assertEqual(events[1].data, "line1\nline2")

    def test_jsonrpc_roundtrip_and_validation(self):
        wire = encode_jsonrpc_request(7, "tools/call", {"name": "calc", "arguments": {"x": 1}})
        self.assertTrue(wire.endswith("\n"))
        parsed = decode_jsonrpc_message(wire)
        self.assertEqual(parsed["id"], 7)
        self.assertEqual(parsed["method"], "tools/call")
        with self.assertRaises(ValueError):
            decode_jsonrpc_message('{"jsonrpc":"1.0","id":1}')


if __name__ == "__main__":
    unittest.main()
