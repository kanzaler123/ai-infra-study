# Lab · Online Softmax 与分块 FlashAttention-2 Forward (`flash-attention`)

- **硬件适配**：
  - Tier 0 (CPU)：跑 `test_correctness.py` 在任意非整除序列长度（如 `N=97`）下验证 Online Softmax 分块算法与朴素 Attention 的数值完全等价（`atol=1e-5`），并断言中间打分缓冲不超过 `block_m × block_n`（零 $N\times N$ 落盘）。
  - Tier 1/2 (NVIDIA GPU)：在验证完数值逻辑后，可对照讲义 `§3` 迁移到 Triton `@triton.jit` 内核实测 1K–8K 序列速度与显存曲线。
- **运行验证**：`python scripts/run-labs.py --node flash-attention`
