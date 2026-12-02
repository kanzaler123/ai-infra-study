"""Fault-Injection Drill for `network-sse-rpc`.

Demonstrates two classic wire-protocol bugs in LLM/MCP stacks:
  1. Naive per-chunk SSE splitting breaking on cross-chunk boundaries & multiline `data:` frames.
  2. Missing JSON-RPC `id` routing (FIFO queue assumption) corrupting out-of-order tool results.

Run directly:
    python scripts/run-labs.py --node network-sse-rpc --mode bugs
"""

from __future__ import annotations

import json
from solution import JsonRpcResponseRouter, SSEParser


def drill_broken_sse_splitting() -> None:
    print("=== [Bug 1] Naive chunk.split('\\n\\n') breaks multiline & split SSE frames ===")
    chunks = [
        "event: delta\ndata: line_one\nda",
        "ta: line_two\n\ndata: final_token\n\n",
    ]

    # BUG: assuming every TCP recv() aligns with "\n\n" and only takes the first `data:` line
    naive_events: list[str] = []
    for ch in chunks:
        for block in ch.split("\n\n"):
            for line in block.split("\n"):
                if line.startswith("data: "):
                    naive_events.append(line[6:])
                    break  # drops subsequent `data:` lines & misses split "da"+"ta:"!

    parser = SSEParser()
    fixed_events = [ev.data for ch in chunks for ev in parser.feed(ch)]

    print(f"  BUGGY naive split : {naive_events!r}  <- lost 'line_two' due to TCP chunk split!")
    print(f"  FIXED SSEParser   : {fixed_events!r}  <- intact multiline payload!\n")
    assert naive_events != fixed_events
    assert fixed_events == ["line_one\nline_two", "final_token"]


def drill_missing_jsonrpc_id_routing() -> None:
    print("=== [Bug 2] Missing JSON-RPC `id` routing (FIFO queue corrupts out-of-order responses) ===")
    # Client sent: id=1 (slow DB query), id=2 (fast math), id=3 (medium search)
    # Server finishes out of order: id=2 -> id=3 -> id=1
    sent_order = [1, 2, 3]
    wire_responses = [
        json.dumps({"jsonrpc": "2.0", "id": 2, "result": "42 (math)"}),
        json.dumps({"jsonrpc": "2.0", "id": 3, "result": "docs (search)"}),
        json.dumps({"jsonrpc": "2.0", "id": 1, "result": "rows (slow_db)"}),
    ]

    # BUG: matching incoming lines positionally against FIFO sent_order without checking `id`
    buggy_map = {req_id: json.loads(line)["result"] for req_id, line in zip(sent_order, wire_responses)}

    # FIX: correlate strictly by `msg["id"]`
    router = JsonRpcResponseRouter()
    for rid in sent_order:
        router.register(rid)
    for line in wire_responses:
        router.feed_line(line + "\n")
    fixed_map = {rid: router.get_response(rid)["result"] for rid in sent_order}

    print(f"  BUGGY FIFO map : {buggy_map}  <- request #1 got #2's answer!")
    print(f"  FIXED ID router: {fixed_map}  <- exact 1:1 correlation!")
    assert buggy_map[1] != "rows (slow_db)"
    assert fixed_map[1] == "rows (slow_db)" and fixed_map[2] == "42 (math)"


if __name__ == "__main__":
    drill_broken_sse_splitting()
    drill_missing_jsonrpc_id_routing()
    print("\nAll network-sse-rpc fault-injection drills observed and verified.")
