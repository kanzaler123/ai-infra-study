# Lab · 多轮 Agent 前缀与 KV 缓存 TTL 保活仿真 (`agentic-prefix-kv`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node agentic-prefix-kv` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，按 docstring 补全链式前缀块哈希、`PrefixKVCache`（含 Continuum 风格 TTL 保活与高水位驱逐）及多轮工作负载仿真；
  3. 反复运行 `python scripts/run-labs.py --node agentic-prefix-kv` 直到全部测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node agentic-prefix-kv --mode bugs`，观察动态时间戳破坏前缀、非链式哈希错误碰撞以及 `TTL=0` 提前驱逐风暴；
  5. 如卡壳，可对照 `solution.py` 核对实现细节。

## 实验目标
1. 实现链式前缀块哈希 `chunk_prefix_hashes`（对应 vLLM APC / LMCache `H_i = sha256(H_{i-1} || chunk_i)`），确保前序任意 Token 变更都会使后续块哈希级联失效。
2. 实现有界容量的 `PrefixKVCache`，支持最长连续前缀匹配与 **Continuum KV Cache TTL 保活策略**（在工具等待窗口内优先驱逐已过期块，仅在全池被钉驻时按最早过期时间优雅回退）。
3. 量化对比多轮工具调用 Agent 在 `TTL=0`（立即驱逐）与 `TTL > tool_wait_s`（保活）下的缓存命中率、重算 Token 节省量与平均作业完成时间（JCT）。
