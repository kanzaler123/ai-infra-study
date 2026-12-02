"""Stage 0A · testing-debugging 红灯驱动 Kata 练习模板。

运行测试（初始应全部红灯 [TODO]）：
    python scripts/run-labs.py --node testing-debugging
"""

from __future__ import annotations

import logging
from typing import Any, Callable


def redact_secrets(text: str) -> str:
    """将日志文本中的敏感凭证统一脱敏为 `[REDACTED]`。

    至少需覆盖以下三类常见泄露模式（且多次调用应幂等、不误伤普通日志）：
    1. `Bearer <token>` -> `Bearer [REDACTED]`（不区分 Bearer 大小写）
    2. `sk-<8位及以上字母/数字/下划线/短横>` -> `[REDACTED]`
    3. `api_key=<val>` / `token=<val>` / `secret=<val>`（分隔符支持 `=` 或 `:`，不区分键名大小写）
       -> 保留键名与分隔符，仅将值替换为 `[REDACTED]`
    """
    # TODO(Kata): 用正则实现三类敏感凭证脱敏
    raise NotImplementedError("TODO(Kata): implement redact_secrets")


class JsonLogFormatter(logging.Formatter):
    """输出紧凑单行 JSON（JSONL）并自动执行密钥脱敏的日志格式化器。

    格式化结果必须是单行合法 JSON 字符串（不含换行符），包含以下键：
    - `"ts"`: str，UTC ISO-8601 时间戳
    - `"level"`: str（如 `"INFO"`, `"ERROR"`）
    - `"logger"`: str（`record.name`）
    - `"message"`: str（`record.getMessage()` 经过 `redact_secrets` 脱敏后的结果）
    - 可选 `"request_id"`: 若 `record` 带有非空 `request_id` 属性（通过 `extra={"request_id": ...}`），写入字符串
    - 可选 `"error_type"`: 若 `record.exc_info` 附带异常类型，写入其类名（如 `"ZeroDivisionError"`）
    """

    def format(self, record: logging.LogRecord) -> str:
        # TODO(Kata): 构造单行 JSON 日志并应用 redact_secrets 脱敏
        raise NotImplementedError("TODO(Kata): implement JsonLogFormatter.format")


def parse_traceback_summary(tb_text: str) -> dict[str, Any]:
    """解析标准 Python Traceback 字符串，提取异常摘要与从外到内的堆栈帧。

    返回字典必须包含以下 4 个键：
    - `"exception_type"`: str（如 `"ValueError"` 或 `"json.decoder.JSONDecodeError"`）
    - `"exception_message"`: str（冒号后的原因说明，若无则为空字符串）
    - `"frames"`: list[dict]，每帧格式 `{"file": str, "line": int, "function": str}`，按外层到内层排序
    - `"root_frame"`: dict | None，即最内层案发帧 `frames[-1]`（若无帧则为 None）

    若输入为空白文本或不含有效异常行，抛出 ValueError。
    """
    # TODO(Kata): 用正则解析 Traceback 中的 File/line/in 帧与最底行异常类型/消息
    raise NotImplementedError("TODO(Kata): implement parse_traceback_summary")


def fetch_and_parse_json(fetcher: Callable[[str], str], url: str) -> dict[str, Any]:
    """通过依赖注入调用 `fetcher(url)` 获取文本并校验解析为 JSON 字典对象。

    要求：
    1. 若 `url` 去除空白后为空字符串，抛出 ValueError。
    2. 调用 `raw = fetcher(url)`（若 `fetcher` 抛出网络等异常，直接向外传播）。
    3. 若返回内容非字符串、为空、不是合法 JSON，或解析结果不是 `dict`（例如是 JSON 数组 `[1, 2]`），
       均抛出 ValueError。
    4. 校验通过后返回解析得到的 `dict`。
    """
    # TODO(Kata): 实现参数校验、依赖注入调用与严格 JSON 字典解析
    raise NotImplementedError("TODO(Kata): implement fetch_and_parse_json")
