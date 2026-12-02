# Lab Kata · Online Softmax 与分块 FlashAttention-2 Forward (`flash-attention`)

- **硬件适配**：
  - Tier 0 (CPU)：在非整除序列长度（如 `N=97`）下验证 Online Softmax 分块前向与朴素 Attention 的数值完全等价（`atol=1e-5`）、验证 `logsumexp` 精确对齐供反向重算，并断言中间打分缓冲不超过 `block_m × block_n`（零 $N\times N$ 落盘）。
  - Tier 1/2 (NVIDIA GPU)：跑通数值逻辑后，可对照讲义 `§3` 迁移到 Triton `@triton.jit` 内核实测 1K–8K 序列速度与显存曲线。

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node flash-attention --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现 `standard_attention` 与外 Q 内 KV 的 `flash_attention_tiled_forward`
3. **跑绿灯**：`python scripts/run-labs.py --node flash-attention`
4. **故障注入演练**：`python scripts/run-labs.py --node flash-attention --mode bugs`（复现漏乘 `alpha` 重缩放与 FP16 无减最大值 `NaN` 爆炸）
5. **参考答案 / 对比演练**：
   - `python scripts/run-labs.py --node flash-attention --mode solution`
   - `python 04-ai-infra-advanced/flash-attention/labs/benchmark.py`
