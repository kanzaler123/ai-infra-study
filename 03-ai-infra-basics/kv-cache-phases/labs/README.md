# Lab Kata · KV Cache 显存账本与增量解码对照 (`kv-cache-phases`)

- **硬件适配**：Tier 0 (CPU) 与 Tier 1 (单卡 NVIDIA GPU) 自动适配。

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node kv-cache-phases --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现 `kv_cache_bytes`、`decode_attention_step_reference` 与 `decode_attention_with_kv_cache`
3. **跑绿灯**：`python scripts/run-labs.py --node kv-cache-phases`（验证 Llama-3-8B / Qwen2.5-7B 精确字节账本，且增量解码与全量重算 `atol=1e-5` 数值等价）
4. **故障注入演练**：`python scripts/run-labs.py --node kv-cache-phases --mode bugs`（复现 GQA/MHA 头数混淆与越界读取脏 KV 槽位污染）
5. **参考答案 / 性能对比**：
   - `python scripts/run-labs.py --node kv-cache-phases --mode solution`
   - `python 03-ai-infra-basics/kv-cache-phases/labs/benchmark.py`
