# Lab Kata · 分组 INT4/AWQ 量化与严格无损投机解码 (`quant-spec-decode`)

- **硬件要求**：Tier 0（纯 CPU + PyTorch，离线即可验证 Per-Group INT4、AWQ 离群通道保护与 15 万次蒙特卡洛无损拒绝采样）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node quant-spec-decode --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `quantize_per_group_int4` & `dequantize_per_group_int4`：对称/非对称分组 INT4 量化反量化；
   - `awq_salient_channel_scale`：AWQ 激活感知逐通道等价缩放（验证变换前后零误差且量化 MSE 暴降）；
   - `speculative_modified_rejection_sample` & `speculative_expected_speedup`：修改版拒绝采样（TVD 趋近 0）与理论加速比公式。
3. **跑绿灯**：`python scripts/run-labs.py --node quant-spec-decode`
4. **故障注入演练**：`python scripts/run-labs.py --node quant-spec-decode --mode bugs`（复现拒绝后直接采原分布 `p` 导致有偏与离群通道炸穿朴素 INT4）
5. **参考答案**：`python scripts/run-labs.py --node quant-spec-decode --mode solution`
