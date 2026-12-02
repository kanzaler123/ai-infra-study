"""Production Fault Drills for structured-tool-call.

Run with:
    python scripts/run-labs.py --node structured-tool-call --mode bugs
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_interleaved_sse_and_truncation() -> None:
    print("=== Drill 1: Interleaved Parallel SSE Chunks & Length Truncation ===")
    frames = [
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c1","function":{"name":"read","arguments":"{\\"path\\":"}}]},"finish_reason":null}]}',
        'data: {"choices":[{"delta":{"tool_calls":[{"index":1,"id":"c2","function":{"name":"read","arguments":"{\\"path\\":\\"b.py\\"}"}}]},"finish_reason":null}]}',
        'data: {"choices":[{"delta":{"tool_calls":[{"index":0,"function":{"arguments":"\\"a.py\\"}"}}]},"finish_reason":null}]}',
        'data: {"choices":[{"delta":{},"finish_reason":"tool_calls"}]}',
    ]
    naive_concat = "".join(
        tc["function"]["arguments"]
        for line in frames
        for tc in (json.loads(line[5:])["choices"][0]["delta"].get("tool_calls") or [])
    )
    print(f"[BUG] Naive concat ignoring index produces corrupted JSON: {naive_concat}")

    asm = solution.SSEToolCallAssembler()
    for line in frames:
        asm.feed_line(line)
    _, calls = asm.finalize()
    assert [json.loads(c.raw_arguments)["path"] for c in calls] == ["a.py", "b.py"]
    print(f"[FIX] SSEToolCallAssembler cleanly separated index 0 & 1: {[c.raw_arguments for c in calls]}")

    trunc = solution.SSEToolCallAssembler()
    trunc.feed_line('data: {"choices":[{"delta":{"tool_calls":[{"index":0,"id":"c9","function":{"name":"read","arguments":"{\\"path\\":\\"a"}}]},"finish_reason":"length"}]}')
    try:
        trunc.finalize()
        raise AssertionError("Should reject truncated output")
    except ValueError as exc:
        print(f"[FIX] Truncation sentinel blocked half-baked JSON: {exc}\n")


def drill_2_dropped_tool_call_id_and_retry_bound() -> None:
    print("=== Drill 2: 1:1 tool_call_id Invariant & Bounded Validation Retry ===")
    schema = {
        "type": "object",
        "required": ["limit"],
        "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 50}},
    }
    disp = solution.ParallelToolDispatcher()
    disp.register("list_logs", schema, lambda a: f"rows={a['limit']}")

    calls = [
        solution.ToolCall("call_ok", "list_logs", '{"limit": 10}'),
        solution.ToolCall("call_bad", "list_logs", '{"limit": true}'),  # Python bool trap!
    ]
    results = disp.dispatch(calls)
    assert [r["tool_call_id"] for r in results] == ["call_ok", "call_bad"]
    assert results[1]["error_kind"] == "SCHEMA_VALIDATION_ERROR"
    print("[FIX] Preserved 1:1 tool_call_id receipts (avoiding HTTP 400) and caught Python bool-as-int trap!")

    attempts = {"n": 0}

    def broken_llm(_msgs):
        attempts["n"] += 1
        return [solution.ToolCall(f"c{attempts['n']}", "list_logs", '{"limit": 999999}')]

    res = solution.run_with_validation_retry(broken_llm, disp, "dump all logs", max_retries=2)
    assert not res["ok"] and res["retries"] == 2 and attempts["n"] == 3
    print(f"[FIX] Bounded retry stopped stubborn hallucinating model after {res['retries']} retries (total calls={attempts['n']}).")


if __name__ == "__main__":
    drill_1_interleaved_sse_and_truncation()
    drill_2_dropped_tool_call_id_and_retry_bound()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
