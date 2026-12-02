# Lab · 上下文编译、大输出外置与前缀稳定 (`context-compiler`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node context-compiler`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `approx_tokens`、`externalize_if_large`、`read_artifact` 与 `compile`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node context-compiler --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node context-compiler --mode bugs`

## 实验目标
1. 实现 Token 预算裁剪与不可变编译投影（不篡改调用方原始 `history`），确保总 Token 严格不超过 `max_tokens`。
2. 对超大工具输出自动外置为确定性可逆句柄（`artifact_store`），支持按偏移切片读取。
3. 保证静态 System Prefix 跨轮次哈希完全稳定，将易变信息置于 `dynamic_footer` 尾部保护 Prefix KV Cache。
