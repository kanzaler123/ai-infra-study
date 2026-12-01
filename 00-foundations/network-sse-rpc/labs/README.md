# Lab · SSE 流式帧解析与 JSON-RPC 2.0 编解码 (`network-sse-rpc`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node network-sse-rpc`

## 实验目标
1. 处理任意 TCP 拆包与 `\r\n` 换行下的 SSE 多行 `data:` 帧与心跳注释行。
2. 完成标准 JSON-RPC 2.0 请求帧编解码与协议版本校验（直接承接阶段 1 `mcp-protocol`）。
