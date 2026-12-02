"""Production Fault Drills for mcp-protocol.

Run with:
    python scripts/run-labs.py --node mcp-protocol --mode bugs
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_stdout_log_pollution() -> None:
    print("=== Drill 1: Stdio stdout Log Pollution Corrupting NDJSON Protocol ===")
    server = solution.MinimalMCPServer()
    server.register_tool("ping", "Ping", {"type": "object"}, lambda _: "pong")

    def buggy_transport(wire: str) -> str | None:
        # Classic stdio MCP production bug: print() writes plain text to stdout before JSON frame
        return "DEBUG: handling request\n" + (server.handle_line(wire) or "")

    bad_client = solution.MinimalMCPClient(buggy_transport)
    try:
        bad_client.request("tools/list")
        raise AssertionError("Should have failed on polluted stdout")
    except RuntimeError as exc:
        print(f"[BUG] Raw print() on stdout crashed framing -> {exc}")

    good_client = solution.MinimalMCPClient(server.handle_line)
    tools = good_client.request("tools/list")["tools"]
    assert [t["name"] for t in tools] == ["ping"]
    print(f"[FIX] Clean NDJSON stdout (logs isolated to stderr) -> tools={[t['name'] for t in tools]}\n")


def drill_2_notification_and_is_error_semantics() -> None:
    print("=== Drill 2: Notification Silence & Protocol-vs-Business Error Boundary ===")
    server = solution.MinimalMCPServer()
    server.register_tool("read_cfg", "Read config", {"type": "object"}, lambda _: (_ for _ in ()).throw(FileNotFoundError("app.toml missing")))
    client = solution.MinimalMCPClient(server.handle_line)

    # 1. Notification must produce zero reply frames
    reply = server.handle_line(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))
    assert reply is None and server.initialized
    print("[FIX] notifications/initialized returned None (zero stray response frames).")

    # 2. Tool business error must return result.isError=True so LLM can self-heal, not RPC crash
    res = client.request("tools/call", {"name": "read_cfg", "arguments": {}})
    assert res["isError"] is True and "FileNotFoundError" in res["content"][0]["text"]
    print(f"[FIX] Tool business failure preserved as MCP result(isError=True): {res['content'][0]['text']}")


if __name__ == "__main__":
    drill_1_stdout_log_pollution()
    drill_2_notification_and_is_error_semantics()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
