# Lab · 上下文编译、大输出外置与前缀稳定 (`context-compiler`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node context-compiler`

## 实验目标
1. 实现 Token 预算裁剪，确保输出严格不超过 `max_tokens`。
2. 对超大工具输出自动外置为可逆句柄（`artifact_store`），防止单条日志挤爆上下文。
3. 保证静态 System Prefix 跨轮次完全不变（承接阶段 5 `agentic-prefix-kv`）。
