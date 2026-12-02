"""Stage 1 Kata Exercise: Minimal JSON-RPC 2.0 MCP Server & Client.

Implement the TODO(Kata) methods below, then verify with:
    python scripts/run-labs.py --node mcp-protocol
"""

from __future__ import annotations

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
        """Process one NDJSON JSON-RPC 2.0 line.

        Requirements:
        1. Invalid JSON -> JSON-RPC error frame with code -32700.
        2. Notification (missing 'id' or id is None) -> update self.initialized on
           'notifications/initialized' and return None (NEVER reply!).
        3. 'initialize' -> return protocolVersion, serverInfo, capabilities={'tools': {}}.
        4. 'tools/list' -> return {'tools': [...]} sorted deterministically by tool name.
        5. 'tools/call' -> unknown tool returns JSON-RPC error (-32602);
           business exception inside tool returns result {'content': [...], 'isError': True};
           success returns result {'content': [{'type': 'text', 'text': str(out)}], 'isError': False}.
        6. Unknown method -> JSON-RPC error frame with code -32601.
        """
        # TODO(Kata): Implement JSON-RPC 2.0 framing and MCP method dispatch.
        raise NotImplementedError("TODO(Kata): implement MinimalMCPServer.handle_line")


class MinimalMCPClient:
    """Zero-SDK JSON-RPC 2.0 MCP Client communicating over a line-oriented transport."""

    def __init__(self, transport: Callable[[str], str | None]) -> None:
        self._transport = transport
        self._seq = 0

    def request(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a JSON-RPC 2.0 Request with incrementing integer id and return resp['result'].

        Raise RuntimeError if transport returns empty/non-JSON frame or a JSON-RPC 'error' object.
        """
        # TODO(Kata): Implement JSON-RPC 2.0 request/response handling.
        raise NotImplementedError("TODO(Kata): implement MinimalMCPClient.request")

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        """Send a JSON-RPC 2.0 Notification (MUST NOT contain 'id') and assert server returns None."""
        # TODO(Kata): Implement JSON-RPC 2.0 notification sending.
        raise NotImplementedError("TODO(Kata): implement MinimalMCPClient.notify")

    def initialize(self, client_name: str = "study-client") -> dict[str, Any]:
        """Perform the 2-step MCP handshake: request('initialize', ...) then notify('notifications/initialized')."""
        # TODO(Kata): Implement the MCP initialize handshake sequence.
        raise NotImplementedError("TODO(Kata): implement MinimalMCPClient.initialize")
