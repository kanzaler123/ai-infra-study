"""Stage 0A · http-json-api 红灯驱动 Kata 练习模板。

运行测试（初始应全部红灯 [TODO]）：
    python scripts/run-labs.py --node http-json-api
"""

from __future__ import annotations

from typing import Any, Iterable


def parse_http_response(raw: bytes) -> dict[str, Any]:
    """解析原始 HTTP/1.1 响应报文字节。

    返回字典必须包含以下 5 个键：
    - `"version"`: str（例如 `"HTTP/1.1"`）
    - `"status_code"`: int（100~599 之间的整数，例如 `200`）
    - `"reason"`: str（例如 `"OK"` 或 `"Too Many Requests"`，可为空字符串）
    - `"headers"`: dict[str, str]（所有 Header 键统一转为小写并去除首尾空白）
    - `"body"`: bytes（`\\r\\n\\r\\n` 之后的原始字节正文，不做解码）

    若报文缺少 `\\r\\n\\r\\n` 分隔、状态行格式非法或 Header 缺少 `:`，抛出 ValueError。
    """
    # TODO(Kata): 拆分状态行、Header 与原始 Body 字节
    raise NotImplementedError("TODO(Kata): implement parse_http_response")


def build_chat_request(
    model: str,
    messages: list[dict[str, str]],
    *,
    api_key: str,
    stream: bool = False,
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> tuple[dict[str, str], bytes]:
    """构造 OpenAI Chat Completions 兼容的 HTTP 请求头与 UTF-8 JSON 字节体。

    校验规则（不满足均抛 ValueError）：
    - `model` 与 `api_key` 去除空白后非空；
    - `messages` 为非空列表，且每条消息为 dict，含合法 `role`
      （`{"system", "user", "assistant", "tool"}` 之一）与 `str` 类型 `content`。

    返回 `(headers, body_bytes)`：
    - `headers`: `{"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}`
    - `body_bytes`: UTF-8 编码的 JSON 字节串，包含 `model`、`messages`、`stream`，
      仅当 `temperature` / `max_tokens` 不为 None 时才包含对应字段。
    """
    # TODO(Kata): 校验参数并组装 headers 与 JSON body_bytes
    raise NotImplementedError("TODO(Kata): implement build_chat_request")


def parse_sse_stream(chunks: Iterable[str]) -> list[dict[str, Any]]:
    """流式解析被任意分片切割的 Server-Sent Events (SSE) 文本块序列。

    要求：
    1. 正确处理跨分片拆包（单条 JSON 或 `\\r\\n\\r\\n` 可能被拆到不同 chunk 中）。
    2. 忽略空事件与以 `:` 开头的 SSE 注释心跳行，以及非 `data:` 元数据行（如 `event:` / `id:`）。
    3. 同一事件内的多条 `data:` 行按规范剥离可选单个前导空格后以 `\\n` 拼接。
    4. 遇到 `data: [DONE]` 立即停止解析并返回此前已解析出的全部 JSON 字典列表。
    """
    # TODO(Kata): 维护缓冲区按事件边界解析 SSE JSON 帧
    raise NotImplementedError("TODO(Kata): implement parse_sse_stream")


def classify_http_retry(
    status_code: int,
    headers: dict[str, str] | None = None,
    attempt: int = 1,
    base_delay_s: float = 0.5,
    max_delay_s: float = 16.0,
) -> tuple[bool, float]:
    """根据 HTTP 状态码与响应头判定是否应当重试以及建议等待秒数。

    规则：
    1. 若 `attempt < 1`、`base_delay_s <= 0` 或 `max_delay_s < base_delay_s`，抛出 ValueError。
    2. 仅 `{408, 429, 500, 502, 503, 504}` 返回可重试；其余状态码（如 200, 400, 401, 403, 404）返回 `(False, 0.0)`。
    3. 当可重试时：优先大小写不敏感地读取 `Retry-After` 数值头（若合法非负则取 `min(max_delay_s, retry_after)`）；
       否则采用带上限指数退避 `min(max_delay_s, base_delay_s * (2 ** (attempt - 1)))`。
    """
    # TODO(Kata): 实现状态码分治与 Retry-After / 指数退避策略
    raise NotImplementedError("TODO(Kata): implement classify_http_retry")
