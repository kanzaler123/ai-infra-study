"""Stage 1 Lab: Minimal JSON-RPC 2.0 MCP Server & Client (Initialize + Tool Discovery/Call)."""

from __future__ import annotations

import json
from typing import Any, Callable


class MinimalMCPServer:
    def __init__(self, name: str = "study-mcp", version: str = "0.1.0") -> None:
        self.name = name
        self.version = version
        self._tools: dict[str, tuple[dict[str, Any], Callable[[dict[str, Any]], Any]]] = {}

    def register_tool(self, name: str, description: str, schema: dict[str, Any], fn: Callable[[dict[str, Any]], Any]) -> None:
        self._tools[name] = ({"name": name, "description": description, "inputSchema": schema}, fn)

    def handle_line(self, raw_json_line: str) -> str:
        req = json.loads(raw_json_line)
        req_id = req.get("id")
        method = req.get("method")
        params = req.get("params") or {}

        try:
            if method == "initialize":
                result = {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {"name": self.name, "version": self.version},
                    "capabilities": {"tools": {}},
                }
            elif method == "tools/list":
                result = {"tools": [meta for meta, _ in self._tools.values()]}
            elif method == "tools/call":
                tool_name = params.get("name")
                if tool_name not in self._tools:
                    raise KeyError(f"Tool not found: {tool_name}")
                _, fn = self._tools[tool_name]
                output = fn(params.get("arguments") or {})
                result = {"content": [{"type": "text", "text": str(output)}], "isError": False}
            else:
                return json.dumps(
                    {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
                )
            return json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result})
        except Exception as exc:
            return json.dumps(
                {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}}
            )


class MinimalMCPClient:
    def __init__(self, transport: Callable[[str], str]) -> None:
        self._transport = transport
        self._seq = 0

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._seq += 1
        wire = json.dumps({"jsonrpc": "2.0", "id": self._seq, "method": method, "params": params or {}})
        resp = json.loads(self._transport(wire))
        if "error" in resp:
            raise RuntimeError(f"MCP error {resp['error']['code']}: {resp['error']['message']}")
        return resp["result"]
