"""Stage 0 Lab: Incremental SSE Parser & JSON-RPC 2.0 Framer."""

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
        self._buf += chunk.replace("\r\n", "\n")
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
            field, _, val = line.partition(":")
            if val.startswith(" "):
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


def encode_jsonrpc_request(req_id: int | str, method: str, params: dict[str, Any] | None = None) -> str:
    payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
    if params is not None:
        payload["params"] = params
    return json.dumps(payload, ensure_ascii=False) + "\n"


def decode_jsonrpc_message(raw_line: str) -> dict[str, Any]:
    msg = json.loads(raw_line)
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        raise ValueError("Invalid JSON-RPC 2.0 message")
    return msg
