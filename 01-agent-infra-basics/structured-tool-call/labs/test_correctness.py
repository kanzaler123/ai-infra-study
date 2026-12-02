"""Correctness test suite for structured-tool-call Kata."""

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
ParallelToolDispatcher = MOD.ParallelToolDispatcher
SSEToolCallAssembler = MOD.SSEToolCallAssembler
ToolCall = MOD.ToolCall
run_with_validation_retry = MOD.run_with_validation_retry
validate_schema = MOD.validate_schema


LOG_SCHEMA = {
    "type": "object",
    "required": ["service", "limit"],
    "additionalProperties": False,
    "properties": {
        "service": {"type": "string", "enum": ["auth", "billing", "gateway"]},
        "limit": {"type": "integer", "minimum": 1, "maximum": 100},
    },
}


class TestStructuredToolCall(unittest.TestCase):
    def test_sse_assembler_merges_interleaved_parallel_calls_and_ignores_usage_chunk(self):
        frames = [
            'data: {"choices":[{"delta":{"content":"Fetching "},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"tool_calls":[{"index":1,"id":"c2","function":{"name":"query","arguments":"{\\"service\\":\\"billing\\","}}]},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"content":"logs..."},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c1","function":{"name":"query","arguments":"{\\"service\\":\\"auth\\",\\"limit\\":10}"}}]},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{"tool_calls":[{"index":1,"function":{"arguments":"\\"limit\\":20}"}}]},"finish_reason":null}]}',
            'data: {"choices":[{"delta":{},"finish_reason":"tool_calls"}]}',
            'data: {"choices":[],"usage":{"total_tokens":42}}',
            "data: [DONE]",
        ]
        asm = SSEToolCallAssembler()
        for f in frames:
            asm.feed_line(f)
        text, calls = asm.finalize()
        self.assertEqual(text, "Fetching logs...")
        self.assertEqual([(c.id, c.name) for c in calls], [("c1", "query"), ("c2", "query")])
        self.assertEqual(json.loads(calls[0].raw_arguments), {"service": "auth", "limit": 10})
        self.assertEqual(json.loads(calls[1].raw_arguments), {"service": "billing", "limit": 20})

    def test_sse_assembler_rejects_length_truncation(self):
        asm = SSEToolCallAssembler()
        asm.feed_line('data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c1","function":{"name":"query","arguments":"{\\"service\\":\\"au"}}]},"finish_reason":"length"}]}')
        with self.assertRaises(ValueError):
            asm.finalize()

    def test_validate_schema_enforces_types_bool_guard_bounds_and_extra_keys(self):
        self.assertEqual(validate_schema({"service": "auth", "limit": 10}, LOG_SCHEMA), [])
        errs = validate_schema({"service": "unknown", "limit": True, "extra": 1}, LOG_SCHEMA)
        self.assertGreaterEqual(len(errs), 3)
        errs_bounds = validate_schema({"service": "auth", "limit": 500}, LOG_SCHEMA)
        self.assertEqual(len(errs_bounds), 1)
        self.assertIn("maximum", errs_bounds[0])

    def test_parallel_dispatcher_preserves_one_to_one_tool_call_id_on_mixed_failures(self):
        disp = ParallelToolDispatcher()
        disp.register("query", LOG_SCHEMA, lambda a: {"service": a["service"], "rows": a["limit"]})
        disp.register("boom", {"type": "object"}, lambda _: (_ for _ in ()).throw(RuntimeError("db down")))

        calls = [
            ToolCall("c1", "query", '{"service":"auth","limit":5}'),
            ToolCall("c2", "query", '{"service":"auth","limit":999}'),
            ToolCall("c3", "query", "{bad json"),
            ToolCall("c4", "missing", "{}"),
            ToolCall("c5", "boom", "{}"),
        ]
        results = disp.dispatch(calls)
        self.assertEqual([r["tool_call_id"] for r in results], ["c1", "c2", "c3", "c4", "c5"])
        self.assertEqual(
            [r["error_kind"] for r in results],
            [None, "SCHEMA_VALIDATION_ERROR", "JSON_PARSE_ERROR", "UNKNOWN_TOOL", "TOOL_RUNTIME_ERROR"],
        )
        self.assertTrue(results[0]["ok"])

    def test_validation_retry_self_heals_and_respects_max_retries_bound(self):
        disp = ParallelToolDispatcher()
        disp.register("query", LOG_SCHEMA, lambda a: f"ok:{a['service']}:{a['limit']}")

        # Case 1: Self-heals on retry #1
        turn = {"n": 0}

        def healing_llm(messages):
            turn["n"] += 1
            if turn["n"] == 1:
                return [ToolCall("c1", "query", '{"service":"payments","limit":10}')]
            self.assertIn("SCHEMA_VALIDATION_ERROR", messages[-1]["content"])
            return [ToolCall("c2", "query", '{"service":"billing","limit":10}')]

        out = run_with_validation_retry(healing_llm, disp, "fetch billing logs", max_retries=2)
        self.assertTrue(out["ok"])
        self.assertEqual(out["retries"], 1)
        self.assertEqual(out["results"][0]["content"], "ok:billing:10")

        # Case 2: Stubborn invalid model stops cleanly after max_retries
        out_fail = run_with_validation_retry(
            lambda _msgs: [ToolCall("cx", "query", '{"service":"bad","limit":0}')],
            disp,
            "always invalid",
            max_retries=2,
        )
        self.assertFalse(out_fail["ok"])
        self.assertEqual(out_fail["retries"], 2)


if __name__ == "__main__":
    unittest.main()
