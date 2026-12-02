"""Stage 0C Reference Solution: Incremental SSE Parser & JSON-RPC 2.0 Router."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Iterator


@dataclass
class SSEEvent:
    event: str
    data: str
    event_id: str | None = None


class SSEParser:
    """Streaming Server-Sent Events parser handling arbitrary TCP chunk splits."""

    def __init__(self) -> None:
        self._buf = ""

    def feed(self, chunk: str) -> Iterator[SSEEvent]:
        # Concatenate BEFORE normalizing CRLF so a "\r\n" split across chunks still merges.
        self._buf = (self._buf + chunk).replace("\r\n", "\n")
        while "\n\n" in self._buf:
            raw_block, self._buf = self._buf.split("\n\n", 1)
            ev = self._parse_block(raw_block)
            if ev is not None:
                yield ev

    def _parse_block(self, block: str) -> SSEEvent | None:
        event_name = "message"
        event_id: str | None = None
        data_lines: list[str] = []
        for line in block.split("\n"):
            if not line or line.startswith(":"):
                continue
            field, sep, val = line.partition(":")
            if sep and val.startswith(" "):
                # WHATWG SSE spec: strip at most ONE leading space after ':'
                val = val[1:]
            if field == "event":
                event_name = val
            elif field == "data":
                data_lines.append(val)
            elif field == "id":
                event_id = val
        if not data_lines:
            return None
        return SSEEvent(event=event_name, data="\n".join(data_lines), event_id=event_id)


def encode_jsonrpc_request(
    req_id: int | str,
    method: str,
    params: dict[str, Any] | None = None,
) -> str:
    """Encode a JSON-RPC 2.0 request as a single NDJSON line."""
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def encode_jsonrpc_notification(
    method: str,
    params: dict[str, Any] | None = None,
) -> str:
    """Encode a JSON-RPC 2.0 notification (MUST NOT include an 'id' field)."""
    payload: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        payload["params"] = params
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def decode_jsonrpc_message(raw_line: str) -> dict[str, Any]:
    """Parse and validate a single JSON-RPC 2.0 frame."""
    try:
        msg = json.loads(raw_line)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON-RPC frame: {exc}") from exc

    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        raise ValueError("Invalid JSON-RPC 2.0 message: missing jsonrpc='2.0'")
    if "result" in msg and "error" in msg:
        raise ValueError("Invalid JSON-RPC 2.0 response: both 'result' and 'error' present")
    return msg


class JsonRpcResponseRouter:
    """Correlates out-of-order JSON-RPC 2.0 responses by `id` and separates notifications."""

    def __init__(self) -> None:
        self._pending: set[int | str] = set()
        self._resolved: dict[int | str, dict[str, Any]] = {}
        self.notifications: list[dict[str, Any]] = []
        self.unknown_responses: list[dict[str, Any]] = []

    def register(self, req_id: int | str) -> None:
        if req_id in self._pending or req_id in self._resolved:
            raise ValueError(f"Duplicate JSON-RPC request id: {req_id!r}")
        self._pending.add(req_id)

    def feed_line(self, raw_line: str) -> str:
        """Route an incoming NDJSON frame.

        Returns one of: 'notification', 'response', 'unknown_id'.
        """
        msg = decode_jsonrpc_message(raw_line)
        if "id" not in msg and "method" in msg:
            self.notifications.append(msg)
            return "notification"
        req_id = msg.get("id")
        if req_id in self._pending:
            self._pending.remove(req_id)
            self._resolved[req_id] = msg
            return "response"
        self.unknown_responses.append(msg)
        return "unknown_id"

    def get_response(self, req_id: int | str) -> dict[str, Any]:
        if req_id not in self._resolved:
            raise KeyError(f"No response received yet for id={req_id!r}")
        return self._resolved[req_id]

    def pending_ids(self) -> set[int | str]:
        return set(self._pending)
