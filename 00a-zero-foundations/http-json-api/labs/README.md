# Lab · HTTP、JSON 与模型 API Kata (`http-json-api`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖，零外网访问）
- **红灯/绿灯验证**：`python scripts/run-labs.py --node http-json-api`
- **参考答案自检**：`python scripts/run-labs.py --node http-json-api --mode solution --no-record`
- **故障演练观察**：`python scripts/run-labs.py --node http-json-api --mode bugs`

## Kata 动手步骤

1. 先执行 `python scripts/run-labs.py --node http-json-api`，确认初始状态为 **`[TODO]` 红灯**。
2. 打开 `exercise.py`，依次实现 4 个无 SDK 协议核心函数：
   - `parse_http_response(raw)`：从原始 HTTP/1.1 响应字节中提取版本、整数状态码、原因短语、全小写 Header 字典与原始 `body` 字节。
   - `build_chat_request(...)`：校验参数并构造 OpenAI Chat Completions 兼容的请求头与 UTF-8 JSON 请求体字节。
   - `parse_sse_stream(chunks)`：具备跨分片缓冲能力的 W3C SSE 解析器，能正确处理任意拆包、注释心跳行、多行 `data:` 与 `data: [DONE]` 终止符。
   - `classify_http_retry(...)`：根据 HTTP 状态码、`Retry-After` 响应头（大小写不敏感）与带上限指数退避策略，返回 `(should_retry, delay_s)`。
3. 运行测试，确认包含本地回环真实 HTTP 交互在内的 5/5 测试全绿！

## 分级提示（卡壳时再展开）

<details>
<summary>提示 1：parse_http_response 如何安全拆分头部和二进制正文？</summary>

- 先检查 `b"\r\n\r\n" in raw`（没有就抛 `ValueError`），用 `head_bytes, body = raw.split(b"\r\n\r\n", 1)` 仅拆一次，确保正文里如果碰巧出现 `\r\n\r\n` 不被误切！
- 状态行用 `status_line.split(" ", 2)` 拆分：`parts[0]` 必须以 `"HTTP/"` 开头，`int(parts[1])` 必须是 100~599 整数，`reason` 为 `parts[2]`（若无则为空串 `""`）。
- 每行 Header 用 `line.split(":", 1)` 拆分，键做 `.strip().lower()`，值做 `.strip()`。

</details>

<details>
<summary>提示 2：parse_sse_stream 如何扛住“把一条 JSON 切成 3 个字节一片”的极端分片？</summary>

- 维护一个字符串缓冲区 `buf = ""`，逐个拼接 `chunk`，并把 `\r\n` 统一替换成 `\n`（注意处理一个 chunk 以 `\r` 结尾、下一个 chunk 以 `\n` 开头的边界，或者先把所有事件按 `\n\n` 切片）。
- 每当 `"\n\n" in buf` 时，循环 `raw_event, buf = buf.split("\n\n", 1)` 处理完整事件：
  - 跳过空行和以 `:` 开头的注释行；
  - 收集所有 `line.startswith("data:")` 的内容：截掉 `"data:"`，如果紧跟一个空格再剥掉 1 个空格；
  - 把该事件的所有 `data` 行用 `"\n"` 拼起来：若等于 `"[DONE]"` 立刻停止并返回已收集结果；否则 `json.loads(...)` 追加入结果列表。
- 迭代结束后，若 `buf.strip()` 仍有残留未加尾空行的事件，也按同样逻辑收尾处理。

</details>

<details>
<summary>提示 3：classify_http_retry 的优先级与退避公式</summary>

- 可重试状态码集合：`{408, 429, 500, 502, 503, 504}`；不在集合中直接返回 `(False, 0.0)`。
- 在集合中时，先把 `headers` 键转小写查找 `"retry-after"`：如果能解析成合法非负浮点数 `ra`，等待时间为 `min(max_delay_s, ra)`。
- 否则使用指数退避：`min(max_delay_s, base_delay_s * (2 ** (attempt - 1)))`。

</details>

## 故障演练 (`bugs.py`) 说明

运行 `python scripts/run-labs.py --node http-json-api --mode bugs` 可直击两个真实线上 API 事故：
1. **Bug 1（盲目重试 401 + 无视 `429 Retry-After`）**：把不可恢复的密钥错硬重试 4 次浪费配额，且对限流只等 0.1 s 被上游持续拒流；对比规范状态分类后的优雅行为。
2. **Bug 2（直接对 TCP 分片 `json.loads` 导致 SSE 崩溃）**：当一条完整的 `data: {...}\n\n` 被网络拆成 3 段到达时，朴素实现直接 `JSONDecodeError` 崩溃，而带事件缓冲的解析器无损还原全部 Token。
