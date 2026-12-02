# Lab · 单元测试、日志与排错 Kata (`testing-debugging`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **红灯/绿灯验证**：`python scripts/run-labs.py --node testing-debugging`
- **参考答案自检**：`python scripts/run-labs.py --node testing-debugging --mode solution --no-record`
- **故障演练观察**：`python scripts/run-labs.py --node testing-debugging --mode bugs`

## Kata 动手步骤

1. 先运行 `python scripts/run-labs.py --node testing-debugging`，确认初始状态为 **`[TODO]` 红灯**。
2. 打开 `exercise.py`，依次完成 4 个工程可观测性与可测试性核心组件：
   - `redact_secrets(text)`：用正则精准脱敏 `Bearer <token>`、`sk-<key>` 以及 `api_key=...`/`token=...`/`secret=...` 敏感凭证，保持正常日志字段不受误伤且多次调用幂等。
   - `JsonLogFormatter(logging.Formatter)`：输出紧凑单行 JSONL 日志（含 `ts`、`level`、`logger`、经脱敏的 `message`，以及可选 `request_id` 与 `error_type`）。
   - `parse_traceback_summary(tb_text)`：解析标准 Python `traceback.format_exc()` 文本，提取 `exception_type`、`exception_message`、外层到内层的全部 `frames` 列表以及最内层案发现场 `root_frame`。
   - `fetch_and_parse_json(fetcher, url)`：通过依赖注入接收 `fetcher` 回调，完成参数校验、JSON 反序列化与根对象为 `dict` 的契约校验，便于零网络确定性单元测试。
3. 运行测试直到 5/5 单元测试全绿！

## 分级提示（卡壳时再展开）

<details>
<summary>提示 1：redact_secrets 如何避免误伤正常文本且保证幂等？</summary>

- 用三条清晰正则顺序替换即可：
  1. `Bearer` 头：`re.compile(r"(?i)(Bearer\s+)(?!\[REDACTED\])[A-Za-z0-9._~+/=-]{6,}")` → `r"\1[REDACTED]"`
  2. `sk-` 风格密钥：`re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")` → `"[REDACTED]"`
  3. 键值对/URL 查询参数：`re.compile(r"(?i)\b(api_key|token|secret)(\s*[=:]\s*)(?!\[REDACTED\])([^\s,&\"';]+)")` → `r"\1\2[REDACTED]"`
- 加入负向前瞻 `(?!\[REDACTED\])` 可以确保对同一段文本调用两次 `redact_secrets` 结果完全一致！

</details>

<details>
<summary>提示 2：JsonLogFormatter 如何读取 extra 里的 request_id 与异常类型？</summary>

- 通过 `logging.Logger.info("...", extra={"request_id": "req-1"})` 传入的字段会直接挂在 `record` 属性上，用 `getattr(record, "request_id", None)` 安全读取；仅当非 `None` 时才写入 JSON 字典。
- 当调用 `logger.error("...", exc_info=True)` 时，`record.exc_info` 是一个三元组 `(exc_type, exc_val, exc_tb)`，若 `record.exc_info and record.exc_info[0]` 存在，则 `entry["error_type"] = record.exc_info[0].__name__`。
- `ts` 用 `datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat()` 生成标准 UTC 时间戳。

</details>

<details>
<summary>提示 3：parse_traceback_summary 如何匹配堆栈帧与最后一行异常？</summary>

- 匹配每一帧的正则：`re.compile(r'^\s*File "([^"]+)", line (\d+), in (.+)$')`，将每个匹配转为 `{"file": m.group(1), "line": int(m.group(2)), "function": m.group(3).strip()}`。
- 过滤掉尾部空行后，最后一行就是异常摘要行（如 `ValueError: bad input` 或无冒号的 `RuntimeError`）：
  - 若包含 `:`，按第一个 `:` 拆出 `exception_type` 和 `exception_message`（去首尾空白）；
  - 否则整行为 `exception_type`，`exception_message = ""`。
- `root_frame` 即 `frames[-1] if frames else None`（最内层案发帧）。

</details>

## 故障演练 (`bugs.py`) 说明

运行 `python scripts/run-labs.py --node testing-debugging --mode bugs` 可直观对比两类经典调试灾难：
1. **Bug 1（静默吞异常 + 日志明文泄密）**：演示 `except Exception: pass` 与 `print(headers)` 如何掩盖故障并泄漏 `sk-...` 密钥，对比 `JsonLogFormatter` 自动脱敏 + 记录 `error_type` 与堆栈。
2. **Bug 2（硬编码外部状态导致 Flaky Test vs 依赖注入确定性测试）**：演示将时间/外部调用写死在函数里导致的随机红灯，对比通过注入确定性 `fetcher` 实现 100% 稳定单测。
