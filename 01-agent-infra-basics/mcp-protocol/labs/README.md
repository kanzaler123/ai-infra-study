# Lab · 最小 MCP Client / Server 协议握手与工具路由 (`mcp-protocol`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node mcp-protocol`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `MinimalMCPServer.handle_line` 与 `MinimalMCPClient` 协议方法
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node mcp-protocol --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node mcp-protocol --mode bugs`

## 实验目标
1. 基于 JSON-RPC 2.0 跑通 `initialize` 能力协商、`notifications/initialized` 静默通知、`tools/list` 确定性排序发现与 `tools/call` 执行。
2. 正确区分协议级错误（`-32700` / `-32601` / `-32602`）与工具业务级失败（`result.isError = True`）。
3. 识别并拦截 `stdio` 传输层 `stdout` 日志污染导致的 NDJSON 帧损毁。
