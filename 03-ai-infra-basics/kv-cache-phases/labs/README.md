# Lab · KV Cache 显存账本与增量解码对照 (`kv-cache-phases`)

- **硬件适配**：Tier 0 (CPU) 与 Tier 1 (单卡 NVIDIA GPU) 自动适配。
- **运行验证**：`python scripts/run-labs.py --node kv-cache-phases`
- **性能对比**：`python 03-ai-infra-basics/kv-cache-phases/labs/benchmark.py`

## 实验目标
1. 验证 Llama-3-8B 在 32K 上下文下精确占用 `4.00 GiB` KV Cache。
2. 验证有 KV Cache 的增量注意力输出与每步全量重算数值完全一致（`atol=1e-5`），且纯张量净字节数与理论公式 100% 吻合。
