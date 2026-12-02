# Lab Kata · GGUF 块量化（Q8_0 / Q4_K）、mmap 内存估算与 MoE 异构卸载 (`edge-llamacpp-gguf`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，离线即可跑通 `Q8_0`、`Q4_K` 二级超块 Nibble 打包、GGUF `mmap` 工作集抖动检测与 671B 级 MoE 异构卸载调度器）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node edge-llamacpp-gguf --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `quantize_q8_0` & `dequantize_q8_0`：每 32 权重对称 INT8 块量化（$8.50\text{ bpw}$）与全零块防除零；
   - `quantize_q4_k_superblock` & `dequantize_q4_k_superblock`：256 权重（8×32）二级超块量化（6-bit 子块 `scale/min` + 4-bit Nibble 位打包，$4.50\text{ bpw}$）；
   - `estimate_gguf_mmap_footprint`：GGUF 权重 + KV Cache 在 GPU VRAM 与 CPU RAM 中的分布估算，以及 `vram_oom` / `thrashing_risk` 判定；
   - `plan_moe_hybrid_offload`：MoE 热稠密部优先钉 GPU、冷路由专家留 CPU 就地计算的异构调度与延迟对比。
3. **跑绿灯**：`python scripts/run-labs.py --node edge-llamacpp-gguf`
4. **故障注入演练**：`python scripts/run-labs.py --node edge-llamacpp-gguf --mode bugs`（复现 `mmap` 超物理内存触发 SSD Thrashing 与 MoE 朴素 PCIe 权重搬运灾难）
5. **参考答案**：`python scripts/run-labs.py --node edge-llamacpp-gguf --mode solution`

## 渐进式提示（卡壳时逐级展开）

<details><summary>Hint 1：概念与数据结构提示</summary>

- `Q8_0` 将最后一维按 `block_size=32` 切块，每块只需 1 个最大绝对值导出的标量 `scale = max(|block|) / 127.0`。
- `Q4_K` 超块形状为 `[..., num_superblocks, 8, 32]`：每个 32-元素子块先求非负偏移 `raw_m = -min(0, block.min)` 与步长 `raw_s = (block.max - min(0, block.min)) / 15.0`，再在 8 个子块维度上做二级 6-bit 量化（分母 `63.0`）。
- 4-bit Nibble 打包：偶数位放低 4 位 `lo & 0x0F`，奇数位放高 4 位 `(hi & 0x0F) << 4`，按位或合成 1 字节 `uint8`，长度减半。

</details>

<details><summary>Hint 2：核心数学与算法思路</summary>

- `Q4_K` 反量化：`eff_s = d * q_scales`、`eff_m = dmin * q_mins`，解包后还原为 `eff_s * q4 - eff_m`。注意 `bpw` 按标准 `block_q4_K` 结构体每 256 权重占 `144` 字节核算，固定等于 `144 * 8 / 256 = 4.5`。
- `estimate_gguf_mmap_footprint`（统一使用 GiB = $1024^3$ 字节，参数量按 $10^9$ 计）：
  - `model_gib = (num_params_b * 1e9 * (bpw / 8.0)) / (1024 ** 3)`
  - `kv_gib = (2 * n_layers * n_kv_heads * head_dim * ctx_len * kv_bytes) / (1024 ** 3)`
  - 卸载比例 `gpu_frac = min(max(gpu_layers, 0), n_layers) / n_layers`，按比例拆分到 GPU VRAM 与 CPU RAM。
- `plan_moe_hybrid_offload` 两阶段贪心放置：
  1. 先把全部层的 `dense_gb`（Attention + Router + Shared Expert）优先放入 GPU（只要装得下）；
  2. 剩余 VRAM 预算再逐层装入 `routed_experts_gb`（装不下的冷路由专家留在 CPU）；
  3. 计算 `hybrid_compute_ms`（GPU 扫热部 + GPU 侧激活专家；CPU 扫 CPU 侧激活专家；PCIe 仅对冷专家在 CPU 的层传双向 `2 * activation_mb_per_layer`）以及 `naive_pcie_stream_ms`（CPU 侧激活专家经 PCIe 传给 GPU）。

</details>

<details><summary>Hint 3：边界条件与排坑检查</summary>

- **全零块防 NaN**：当某个 `Q8_0` 块或 `Q4_K` 子块/超块全为 `0` 时，`scale` 或 `d` 为 `0.0`，除法前务必用 `torch.where(scale > 0, ..., 0)` 或 `.clamp_min(1e-12)` 避免产生 `NaN/Inf`。
- **字节单位统一**：`plan_moe_hybrid_offload` 中 `activation_mb_per_layer` 单位是 MB（按 $1024$ 换算为 GB，即 `mb / 1024.0`），带宽单位是 `GB/s`，结果时间统一换算成毫秒（`* 1000.0`）。
- **MoE 活跃比例**：对于非 MoE 层或 `routed_experts_gb == 0` 的层，不需要跨 PCIe 传冷专家激活。

</details>
