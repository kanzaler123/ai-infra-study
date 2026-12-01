# Lab · PyTorch Stride、精度单位与异步 CUDA 计时 (`pytorch-internals`)

- **硬件适配**：
  - Tier 0 (CPU)：运行 `test_correctness.py` 完整验证 Stride 零拷贝、BF16/INT4 GiB 单位与 Transformer FLOPs 拐点。
  - Tier 1 (单卡 NVIDIA GPU)：运行 `python benchmark.py` 亲眼对比无同步 `perf_counter` 与真实 `CUDA Event` 的计时偏差。
- **运行验证**：`python scripts/run-labs.py --node pytorch-internals`
