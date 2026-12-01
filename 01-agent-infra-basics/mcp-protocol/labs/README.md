# Lab · 最小 MCP Client / Server 协议握手与工具路由 (`mcp-protocol`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node mcp-protocol`

## 实验目标
1. 基于 JSON-RPC 2.0 跑通 `initialize` 能力协商、`tools/list` 发现与 `tools/call` 执行。
2. 验证未知方法/工具返回标准 JSON-RPC Error Frame（`-32601` / `-32000`）。
