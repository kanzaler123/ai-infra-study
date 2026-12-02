"""Stage 0C Kata Exercise: Incremental SSE Parser & JSON-RPC 2.0 Router.

Run tests (starts RED until you implement the TODOs):
    python scripts/run-labs.py --node network-sse-rpc
Compare with reference solution:
    python scripts/run-labs.py --node network-sse-rpc --mode solution
Run fault-injection drill:
    python scripts/run-labs.py --node network-sse-rpc --mode bugs
"""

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
    """Streaming Server-Sent Events parser handling arbitrary TCP chunk splits.

    Requirements:
    - Buffer incoming chunks and normalize `\\r\\n` to `\\n` AFTER concatenation (handles split CRLF).
    - Split complete event blocks on blank lines (`\\n\\n`).
    - Ignore comment lines starting with `:` (e.g. `: keep-alive`) and empty lines.
    - Strip at most ONE leading space after `:` per WHATWG SSE spec (`data:  x` -> `' x'`).
    - Join multiple `data:` lines in the same block with `\\n`.
    - Default `event` name to `'message'`; skip blocks containing no `data:` lines.
    """

    def __init__(self) -> None:
        self._buf = ""

    def feed(self, chunk: str) -> Iterator[SSEEvent]:
        # TODO(Kata): Incrementally buffer chunks and yield parsed SSEEvent objects.
        raise NotImplementedError("TODO(Kata): implement SSEParser.feed()")


def encode_jsonrpc_request(
    req_id: int | str,
    method: str,
    params: dict[str, Any] | None = None,
) -> str:
    """Encode a JSON-RPC 2.0 request as a newline-delimited JSON string (`...\\n`)."""
    # TODO(Kata): Serialize {"jsonrpc": "2.0", "id": req_id, "method": method, ...} + "\n".
    raise NotImplementedError("TODO(Kata): implement encode_jsonrpc_request()")


def encode_jsonrpc_notification(
    method: str,
    params: dict[str, Any] | None = None,
) -> str:
    """Encode a JSON-RPC 2.0 notification (MUST omit the 'id' field) ending in `\\n`."""
    # TODO(Kata): Serialize {"jsonrpc": "2.0", "method": method, ...} + "\n" WITHOUT 'id'.
    raise NotImplementedError("TODO(Kata): implement encode_jsonrpc_notification()")


def decode_jsonrpc_message(raw_line: str) -> dict[str, Any]:
    """Parse and validate a single JSON-RPC 2.0 frame.

    Requirements:
    - Raise `ValueError` on malformed JSON, non-dict payload, or `jsonrpc != "2.0"`.
    - Raise `ValueError` if a response contains BOTH `"result"` and `"error"`.
    """
    # TODO(Kata): Parse JSON and enforce JSON-RPC 2.0 structural invariants.
    raise NotImplementedError("TODO(Kata): implement decode_jsonrpc_message()")


class JsonRpcResponseRouter:
    """Correlates out-of-order JSON-RPC 2.0 responses by `id` and separates notifications."""

    def __init__(self) -> None:
        self._pending: set[int | str] = set()
        self._resolved: dict[int | str, dict[str, Any]] = {}
        self.notifications: list[dict[str, Any]] = []
        self.unknown_responses: list[dict[str, Any]] = []

    def register(self, req_id: int | str) -> None:
        """Register an in-flight request id; raise ValueError on duplicate id."""
        # TODO(Kata): Track in-flight request id.
        raise NotImplementedError("TODO(Kata): implement JsonRpcResponseRouter.register()")

    def feed_line(self, raw_line: str) -> str:
        """Decode and route one incoming NDJSON line.

        Returns:
        - `'notification'` if message has `'method'` and no `'id'` (append to `self.notifications`).
        - `'response'` if message `'id'` matches a pending request (move to resolved map).
        - `'unknown_id'` otherwise (append to `self.unknown_responses`).
        """
        # TODO(Kata): Decode frame and route by `id` or notification type.
        raise NotImplementedError("TODO(Kata): implement JsonRpcResponseRouter.feed_line()")

    def get_response(self, req_id: int | str) -> dict[str, Any]:
        """Return resolved response dict for `req_id`, or raise KeyError if unresolved."""
        # TODO(Kata): Return the correlated response.
        raise NotImplementedError("TODO(Kata): implement JsonRpcResponseRouter.get_response()")

    def pending_ids(self) -> set[int | str]:
        return set(self._pending)
