# Lab Kata · CuTe Layout/Swizzle、MXFP4/NVFP4 微缩放与 Fused Linear CE (`blackwell-cute-fp4`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，离线完整验证 CuTe Layout 坐标映射、`Swizzle<B,M,S>` 零 Bank 冲突、OCP MXFP4 vs NVIDIA NVFP4 精确码表微缩放量化，以及大词表 Fused Linear Cross-Entropy 零 `logits` 落盘与精确梯度等价）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node blackwell-cute-fp4 --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `cute_layout_offset`、`cute_swizzle` & `count_bank_conflicts`：CuTe 逻辑坐标到物理偏移映射、`Swizzle<B,M,S>` 自逆位异或洗牌，以及考虑同字广播的 32-Bank 冲突模拟器；
   - `quantize_mxfp4` & `dequantize_mxfp4`：每 32 元素共享 E8M0（2-幂）尺度的 OCP MXFP4（E2M1）编解码；
   - `quantize_nvfp4` & `dequantize_nvfp4`：每 16 元素共享 FP8 E4M3 精细尺度 + 全局 FP32 尺度的 Blackwell NVFP4 编解码；
   - `fused_linear_cross_entropy_chunked`：按 `chunk_size` 分块流式计算 Loss、`grad_hidden`、`grad_weight`（绝不物化完整 `[N, V]` `logits`）并核算显存压缩倍数。
3. **跑绿灯**：`python scripts/run-labs.py --node blackwell-cute-fp4`
4. **故障注入演练**：`python scripts/run-labs.py --node blackwell-cute-fp4 --mode bugs`（复现未 Swizzle 列访存触发 8-way Bank Conflict 与大词表全量落盘显存峰值对比）
5. **参考答案**：`python scripts/run-labs.py --node blackwell-cute-fp4 --mode solution`

## 渐进式提示（卡壳时逐级展开）

<details><summary>Hint 1：概念与数据结构提示</summary>

- `cute_swizzle(offset, b_bits, m_base, s_shift)` 严格遵循位运算：`mask = ((1 << b_bits) - 1) << m_base`，返回 `offset ^ ((offset >> s_shift) & mask)`。
- `count_bank_conflicts(byte_offsets, num_banks=32, bank_width_bytes=4)`：每个字节偏移对应的 4B 字地址是 `word = off // bank_width_bytes`，其所属 Bank 为 `bank = word % num_banks`。对每个 Bank 统计去重后的 `word` 集合大小（同一 `word` 属于硬件广播，不产生额外冲突），取所有 Bank 的最大值即为冲突路数（`1` 表示无冲突）。
- FP4 E2M1 的 8 个非负网格值为 `[0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0]`；可用 3 bit 存幅值索引 `0..7`、最高第 4 bit（`0x08`）存符号位，完美放进 4-bit 码字 `0..15`！

</details>

<details><summary>Hint 2：核心数学与算法思路</summary>

- **MXFP4 (`block_size=32`)**：每块求 `amax = max(|block|)`；若 `amax > 0`，`scale = 2 ** ceil(log2(amax / 6.0))`（纯 2 的整数次幂 E8M0），否则 `scale = 0.0`。归一化 `block / scale` 后就近匹配 E2M1 码表。`bpw = 4.0 + 8.0 / block_size = 4.25`。
- **NVFP4 (`block_size=16`)**：
  1. `global_scale = max(|x|) / (6.0 * 448.0)`（全零张量取 `1.0`）；
  2. 每块理想局部尺度 `raw_local = (amax / 6.0) / global_scale`；
  3. 用 `torch.frexp` 模拟 FP8 E4M3 正数精度（3 位有效尾数，即 `m_q = round(m * 16.0) / 16.0`，夹紧范围 `[2^-9, 448.0]`）；
  4. 有效尺度 `eff_scale = global_scale * local_scale_e4m3`，归一化后映射 E2M1。`bpw = 4.0 + 8.0 / block_size = 4.5`。
- **Fused Linear CE**：先算全局有效 Token 数 `n_valid = (targets != ignore_index).sum()`。按 `chunk_size` 遍历 `[s:e]`：
  - `logits_c = h_c @ weight.T`
  - 数值稳定 `log_probs = logits_c - torch.logsumexp(logits_c, dim=-1, keepdim=True)`，`probs = log_probs.exp()`
  - 有效行累计 NLL 损失；令 `d_logits = probs`，有效行目标列减 `1.0`，无效行整行清零，整体除以 `n_valid`；
  - `grad_hidden[s:e] = d_logits @ weight`；`grad_weight += d_logits.T @ h_c`。

</details>

<details><summary>Hint 3：边界条件与排坑检查</summary>

- `cute_layout_offset` 需校验 `len(coord) == len(shape) == len(stride)` 且 `0 <= c < s`，越界抛出 `ValueError`。
- `quantize_mxfp4` 与 `quantize_nvfp4` 遇到全零块时必须保证零输出且无 `NaN/Inf`（注意 `log2(0)` 会出 `-inf`，需先 `.clamp_min(1e-12)` 再配合 `torch.where(amax > 0, ..., 0.0)`）。
- `fused_linear_cross_entropy_chunked` 中计算 `peak_logits_elements` 应为 `min(chunk_size, N) * V`（而非固定 `chunk_size * V`），以正确处理 `N < chunk_size` 的边界情况。

</details>
