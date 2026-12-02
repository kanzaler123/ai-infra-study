"""Stage 1 Lab Reference Solution: Minimal JSON-RPC 2.0 MCP Server & Client."""

from __future__ import annotations

import json
from typing import Any, Callable

PROTOCOL_VERSION = "2025-03-26"


class MinimalMCPServer:
    """Zero-SDK JSON-RPC 2.0 MCP Server supporting initialize, notifications, tools/list, and tools/call."""

    def __init__(self, name: str = "study-mcp", version: str = "0.1.0") -> None:
        self.name = name
        self.version = version
        self.initialized = False
        self._tools: dict[str, tuple[dict[str, Any], Callable[[dict[str, Any]], Any]]] = {}

    def register_tool(
        self,
        name: str,
        description: str,
        schema: dict[str, Any],
        fn: Callable[[dict[str, Any]], Any],
    ) -> None:
        self._tools[name] = ({"name": name, "description": description, "inputSchema": schema}, fn)

    def handle_line(self, raw_json_line: str) -> str | None:
        """Process a single NDJSON JSON-RPC 2.0 frame.

        - Returns None for notifications (requests with no 'id' field).
        - Returns JSON-RPC error frame (-32700 parse error, -32601 unknown method, -32602 unknown tool).
        - Wraps tool runtime exceptions as MCP CallToolResult(isError=True) per spec.
        """
        try:
            req = json.loads(raw_json_line)
        except json.JSONDecodeError as exc:
            return json.dumps(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}},
                ensure_ascii=False,
            )

        if not isinstance(req, dict):
            return json.dumps(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}},
                ensure_ascii=False,
            )

        method = req.get("method")
        params = req.get("params") or {}

        # Notifications have no "id" (or id is None) and MUST NOT receive a response frame.
        if "id" not in req or req.get("id") is None:
            if method == "notifications/initialized":
                self.initialized = True
            return None

        req_id = req["id"]

        if method == "initialize":
            result = {
                "protocolVersion": PROTOCOL_VERSION,
                "serverInfo": {"name": self.name, "version": self.version},
                "capabilities": {"tools": {}},
            }
            return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}, ensure_ascii=False)

        if method == "tools/list":
            tools = [meta for _, (meta, _) in sorted(self._tools.items())]
            return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}, ensure_ascii=False)

        if method == "tools/call":
            tool_name = params.get("name")
            if tool_name not in self._tools:
                return json.dumps(
                    {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": f"Tool not found: {tool_name}"}},
                    ensure_ascii=False,
                )
            _, fn = self._tools[tool_name]
            try:
                output = fn(params.get("arguments") or {})
                result = {"content": [{"type": "text", "text": str(output)}], "isError": False}
            except Exception as exc:
                result = {
                    "content": [{"type": "text", "text": f"{type(exc).__name__}: {exc}"}],
                    "isError": True,
                }
            return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}, ensure_ascii=False)

        return json.dumps(
            {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}},
            ensure_ascii=False,
        )


class MinimalMCPClient:
    """Zero-SDK JSON-RPC 2.0 MCP Client communicating over a line-oriented transport."""

    def __init__(self, transport: Callable[[str], str | None]) -> None:
        self._transport = transport
        self._seq = 0

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._seq += 1
        wire = json.dumps(
            {"jsonrpc": "2.0", "id": self._seq, "method": method, "params": params or {}},
            ensure_ascii=False,
        )
        raw_resp = self._transport(wire)
        if not raw_resp:
            raise RuntimeError(f"Empty transport response for method: {method}")
        try:
            resp = json.loads(raw_resp)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Corrupted stdout frame (non-JSON): {raw_resp!r}") from exc
        if "error" in resp:
            raise RuntimeError(f"MCP error {resp['error']['code']}: {resp['error']['message']}")
        return resp["result"]

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        wire = json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}}, ensure_ascii=False)
        reply = self._transport(wire)
        if reply is not None:
            raise RuntimeError(f"Server violated JSON-RPC 2.0 by replying to notification {method}")

    def initialize(self, client_name: str = "study-client") -> dict[str, Any]:
        info = self.request(
            "initialize",
            {"protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": {"name": client_name}},
        )
        self.notify("notifications/initialized")
        return info
