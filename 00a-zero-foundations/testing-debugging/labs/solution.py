"""Stage 0A · testing-debugging 参考实现（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

import datetime as dt
import json
import logging
import re
from typing import Any, Callable

_BEARER_RE = re.compile(r"(?i)(Bearer\s+)(?!\[REDACTED\])[A-Za-z0-9._~+/=-]{6,}")
_SK_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")
_KV_SECRET_RE = re.compile(r"(?i)\b(api_key|token|secret)(\s*[=:]\s*)(?!\[REDACTED\])([^\s,&\"';]+)")
_FRAME_RE = re.compile(r'^\s*File "([^"]+)", line (\d+), in (.+)$')


def redact_secrets(text: str) -> str:
    """将日志文本中的敏感凭证统一脱敏为 `[REDACTED]`。"""
    masked = _BEARER_RE.sub(r"\1[REDACTED]", text)
    masked = _SK_KEY_RE.sub("[REDACTED]", masked)
    masked = _KV_SECRET_RE.sub(r"\1\2[REDACTED]", masked)
    return masked


class JsonLogFormatter(logging.Formatter):
    """输出紧凑单行 JSON（JSONL）并自动执行密钥脱敏的日志格式化器。"""

    def format(self, record: logging.LogRecord) -> str:
        ts = dt.datetime.fromtimestamp(record.created, tz=dt.timezone.utc).isoformat()
        entry: dict[str, Any] = {
            "ts": ts,
            "level": record.levelname,
            "logger": record.name,
            "message": redact_secrets(record.getMessage()),
        }
        request_id = getattr(record, "request_id", None)
        if request_id is not None and str(request_id).strip():
            entry["request_id"] = str(request_id)
        if record.exc_info and record.exc_info[0] is not None:
            entry["error_type"] = record.exc_info[0].__name__
        return json.dumps(entry, ensure_ascii=False)


def parse_traceback_summary(tb_text: str) -> dict[str, Any]:
    """解析标准 Python Traceback 字符串，提取异常摘要与从外到内的堆栈帧。"""
    if not isinstance(tb_text, str) or not tb_text.strip():
        raise ValueError("Traceback text must be a non-empty string")

    lines = [line.rstrip("\r\n") for line in tb_text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Traceback text contains no lines")

    frames: list[dict[str, Any]] = []
    for line in lines:
        match = _FRAME_RE.match(line)
        if match:
            frames.append(
                {
                    "file": match.group(1),
                    "line": int(match.group(2)),
                    "function": match.group(3).strip(),
                }
            )

    last_line = lines[-1].strip()
    if last_line.startswith("Traceback (most recent call last):") or _FRAME_RE.match(last_line):
        raise ValueError(f"Malformed traceback missing exception line: {last_line!r}")

    if ":" in last_line:
        exc_type, exc_msg = last_line.split(":", 1)
        exc_type = exc_type.strip()
        exc_msg = exc_msg.strip()
    else:
        exc_type = last_line
        exc_msg = ""

    if not exc_type or any(ch.isspace() for ch in exc_type):
        raise ValueError(f"Invalid exception type line: {last_line!r}")

    return {
        "exception_type": exc_type,
        "exception_message": exc_msg,
        "frames": frames,
        "root_frame": frames[-1] if frames else None,
    }


def fetch_and_parse_json(fetcher: Callable[[str], str], url: str) -> dict[str, Any]:
    """通过依赖注入调用 `fetcher(url)` 获取文本并校验解析为 JSON 字典对象。"""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url must be a non-empty string")

    raw = fetcher(url)
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError("Fetched response body must be a non-empty JSON string")

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON payload from {url}: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError(f"Expected JSON object (dict), got {type(parsed).__name__}")
    return parsed
