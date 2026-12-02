# Lab · 二进制、浮点与存储延迟 Kata (`computer-bits-mem`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **红灯/绿灯验证**：`python scripts/run-labs.py --node computer-bits-mem`
- **参考答案自检**：`python scripts/run-labs.py --node computer-bits-mem --mode solution --no-record`
- **故障演练观察**：`python scripts/run-labs.py --node computer-bits-mem --mode bugs`

## Kata 动手步骤

1. 运行 `python scripts/run-labs.py --node computer-bits-mem`，确认初始状态为 **`[TODO]` 红灯**。
2. 打开 `exercise.py`，依次完成 4 个底层位运算与显存/延迟计算函数：
   - `inspect_fp32_bits(value)`：用 `struct` 拆出 IEEE-754 FP32 的符号位、8 位指数串、23 位尾数串、去偏指数与分类（`zero`/`subnormal`/`normal`/`inf`/`nan`）。
   - `simulate_bf16_round(value)`：使用**最近偶数舍入（Round-to-Nearest-Even, RNE）**将 FP32 精确舍入为 BF16 并还原为 Python `float`。
   - `estimate_model_memory_bytes(...)`：根据参数量、数据类型（`fp32`/`fp16`/`bf16`/`fp8`/`int8`/`int4`）与 KV 配置，精确算出权重字节数、KV Cache 字节数与总字节数。
   - `estimate_transfer_time_ms(size_bytes, bandwidth_gbps, latency_ms)`：基于物理传输公式 $T = T_{\text{latency}} + \text{Size}/\text{BW}$ 计算总耗时（毫秒）。
3. 运行测试直到 5/5 全绿！

## 分级提示（卡壳时再展开）

<details>
<summary>提示 1：inspect_fp32_bits 如何用位掩码提取 S / E / M？</summary>

- 先将浮点数打包为 32 位大端无符号整数：`bits = struct.unpack(">I", struct.pack(">f", float(value)))[0]`。
- `sign = (bits >> 31) & 1`
- `exp_raw = (bits >> 23) & 0xFF`（8 位，格式化为 `f"{exp_raw:08b}"`）
- `mant_raw = bits & 0x7FFFFF`（23 位，格式化为 `f"{mant_raw:023b}"`）
- 正常数（`0 < exp_raw < 255`）的真实指数 `exponent_unbiased = exp_raw - 127`；特殊值（`exp_raw == 0` 或 `255`）返回 `None`。

</details>

<details>
<summary>提示 2：simulate_bf16_round 的最近偶数舍入（RNE）经典位运算公式</summary>

- 拿到 FP32 的 32 位无符号整数 `u32`：
  - 若 `NaN`（`(u32 & 0x7FFFFFFF) > 0x7F800000`）：保留静默 NaN `(u32 & 0xFFFF0000) | 0x00400000`。
  - 若 `Inf`（`(u32 & 0x7FFFFFFF) == 0x7F800000`）：原样返回。
  - 普通数与零：`lsb = (u32 >> 16) & 1`，`rounded_u32 = (u32 + 0x7FFF + lsb) & 0xFFFF0000`，再用 `struct.unpack(">f", struct.pack(">I", rounded_u32))[0]` 还原为 `float`！
- 自己验证一下刚好卡在一半（低 16 位 `0x8000`）时：`lsb=0` 不进位，`lsb=1` 进位变偶数。

</details>

<details>
<summary>提示 3：estimate_model_memory_bytes 如何避免 int4 产生浮点误差？</summary>

- 建立位宽表 `DTYPE_BITS = {"fp32": 32, "fp16": 16, "bf16": 16, "fp8": 8, "int8": 8, "int4": 4}`。
- 统一用纯整数向上取整公式 `(count * bits + 7) // 8` 计算字节数，即使参数量达千亿级也不会出现浮点精度丢位！
- 别忘了 KV Cache 含 K 和 V **两份张量**，系数是 `2 * num_layers * num_kv_heads * head_dim * kv_tokens`。

</details>

## 故障演练 (`bugs.py`) 说明

运行 `python scripts/run-labs.py --node computer-bits-mem --mode bugs` 可直击两个真实深度学习数值灾难：
1. **Bug 1（大数吃小数 / Swamping）**：在 BF16 精度下向权重 `16.0` 连续累加 `1000` 次微小更新 `0.005`，结果权重一动不动，训练彻底停滞；改用 FP32 主权重累加则精确收敛。
2. **Bug 2（FP16 窄动态范围上溢爆炸）**：数值超过 `65504` 在 FP16 里瞬间变 `inf` 并污染为 `nan`，而同为 16 bit 的 BF16 稳如泰山。
