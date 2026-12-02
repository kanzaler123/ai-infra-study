"""Stage 0A · http-json-api 参考实现（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

import json
from typing import Any, Iterable

_VALID_ROLES = {"system", "user", "assistant", "tool"}
_RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}


def parse_http_response(raw: bytes) -> dict[str, Any]:
    """解析原始 HTTP/1.1 响应报文字节。"""
    if not isinstance(raw, (bytes, bytearray)):
        raise ValueError("raw HTTP response must be bytes")
    sep = b"\r\n\r\n"
    if sep not in raw:
        raise ValueError("Malformed HTTP response: missing CRLF header/body separator")

    head_bytes, body = bytes(raw).split(sep, 1)
    lines = head_bytes.decode("iso-8859-1").split("\r\n")
    if not lines or not lines[0]:
        raise ValueError("Malformed HTTP response: empty status line")

    parts = lines[0].split(" ", 2)
    if len(parts) < 2 or not parts[0].startswith("HTTP/"):
        raise ValueError(f"Malformed HTTP status line: {lines[0]!r}")

    version = parts[0]
    try:
        status_code = int(parts[1])
    except ValueError as exc:
        raise ValueError(f"Invalid HTTP status code: {parts[1]!r}") from exc
    if not (100 <= status_code <= 599):
        raise ValueError(f"HTTP status code out of range: {status_code}")
    reason = parts[2].strip() if len(parts) == 3 else ""

    headers: dict[str, str] = {}
    for line in lines[1:]:
        if not line:
            continue
        if ":" not in line:
            raise ValueError(f"Malformed HTTP header line: {line!r}")
        k, v = line.split(":", 1)
        key = k.strip().lower()
        if not key:
            raise ValueError(f"Empty HTTP header name in line: {line!r}")
        headers[key] = v.strip()

    return {
        "version": version,
        "status_code": status_code,
        "reason": reason,
        "headers": headers,
        "body": body,
    }


def build_chat_request(
    model: str,
    messages: list[dict[str, str]],
    *,
    api_key: str,
    stream: bool = False,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> tuple[dict[str, str], bytes]:
    """构造 OpenAI Chat Completions 兼容的 HTTP 请求头与 UTF-8 JSON 字节体。"""
    if not isinstance(model, str) or not model.strip():
        raise ValueError("model must be a non-empty string")
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("api_key must be a non-empty string")
    if not isinstance(messages, list) or not messages:
        raise ValueError("messages must be a non-empty list")

    validated_messages: list[dict[str, str]] = []
    for idx, msg in enumerate(messages):
        if not isinstance(msg, dict):
            raise ValueError(f"messages[{idx}] must be a dict")
        role = msg.get("role")
        content = msg.get("content")
        if role not in _VALID_ROLES:
            raise ValueError(f"messages[{idx}].role invalid: {role!r}")
        if not isinstance(content, str):
            raise ValueError(f"messages[{idx}].content must be a string")
        validated_messages.append({"role": role, "content": content})

    payload: dict[str, Any] = {
        "model": model.strip(),
        "messages": validated_messages,
        "stream": bool(stream),
    }
    if temperature is not None:
        payload["temperature"] = temperature
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens

    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return headers, body_bytes


def _extract_event_data(block: str) -> str | None:
    data_lines: list[str] = []
    for line in block.split("\n"):
        if not line or line.startswith(":"):
            continue
        if line.startswith("data:"):
            val = line[5:]
            if val.startswith(" "):
                val = val[1:]
            data_lines.append(val)
    if not data_lines:
        return None
    return "\n".join(data_lines)


def parse_sse_stream(chunks: Iterable[str]) -> list[dict[str, Any]]:
    """流式解析被任意分片切割的 Server-Sent Events (SSE) 文本块序列。"""
    events: list[dict[str, Any]] = []
    buf = ""

    for chunk in chunks:
        if not chunk:
            continue
        buf += chunk
        # 统一规范化 CRLF；若末尾恰以 \r 结束，暂留到下一块以防拆开 \r\n
        if buf.endswith("\r"):
            head = buf[:-1].replace("\r\n", "\n")
            buf = head + "\r"
        else:
            buf = buf.replace("\r\n", "\n")

        while "\n\n" in buf:
            block, buf = buf.split("\n\n", 1)
            payload_str = _extract_event_data(block)
            if payload_str is None:
                continue
            if payload_str.strip() == "[DONE]":
                return events
            events.append(json.loads(payload_str))

    # 处理流末尾未附带额外 \n\n 的残余事件
    trailing = buf.replace("\r\n", "\n").strip("\r\n")
    if trailing:
        payload_str = _extract_event_data(trailing)
        if payload_str is not None and payload_str.strip() != "[DONE]":
            events.append(json.loads(payload_str))

    return events


def classify_http_retry(
    status_code: int,
    headers: dict[str, str] | None = None,
    attempt: int = 1,
    base_delay_s: float = 0.5,
    max_delay_s: float = 16.0,
) -> tuple[bool, float]:
    """根据 HTTP 状态码与响应头判定是否应当重试以及建议等待秒数。"""
    if attempt < 1:
        raise ValueError(f"attempt must be >= 1, got {attempt}")
    if base_delay_s <= 0:
        raise ValueError(f"base_delay_s must be > 0, got {base_delay_s}")
    if max_delay_s < base_delay_s:
        raise ValueError("max_delay_s must be >= base_delay_s")

    if status_code not in _RETRYABLE_STATUS_CODES:
        return False, 0.0

    if headers:
        lowered = {k.lower(): v for k, v in headers.items()}
        ra_raw = lowered.get("retry-after")
        if ra_raw is not None:
            try:
                ra_val = float(str(ra_raw).strip())
                if ra_val >= 0.0:
                    return True, min(max_delay_s, ra_val)
            except ValueError:
                pass

    backoff = base_delay_s * (2 ** (attempt - 1))
    return True, min(max_delay_s, float(backoff))
