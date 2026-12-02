# Lab · 并行 SSE 工具调用解析、Schema 强校验与限次自愈重试 (`structured-tool-call`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖、零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node structured-tool-call`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `SSEToolCallAssembler`、`validate_schema`、`ParallelToolDispatcher.dispatch` 与 `run_with_validation_retry`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node structured-tool-call --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node structured-tool-call --mode bugs`

## 实验目标
1. 按 `index` 槽位无损重组交错到达的流式并行 `tool_calls`，并通过 `finish_reason == "length"` 拦截输出截断。
2. 实现零依赖 JSON Schema 校验器（覆盖 `type` / 拒绝 `bool` 冒充 `int`、`enum`、数值与长度边界、`required`、`additionalProperties: false`）。
3. 严守 `tool_call_id` 1:1 回执协议不变量，实现带上限次数（`max_retries`）的校验错误回灌自愈循环。
