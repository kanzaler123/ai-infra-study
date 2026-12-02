# Lab Kata · Roofline 算术强度计算与批大小拐点实测 (`roofline-arithmetic`)

- **硬件适配**：
  - Tier 0 (CPU)：纯 Python/PyTorch 跑通全部 Roofline 算术强度、硬件拐点与经验折扣单测；`benchmark.py` 自动回退至 CPU 维度。
  - Tier 1/2 (NVIDIA GPU)：运行 `benchmark.py` 扫描 `M = 1..1024`，亲眼观察 Memory-bound 斜坡段吞吐随 `M` 线性爬升直至撞上算力屋顶。

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node roofline-arithmetic --mode exercise`（确认全部 `# TODO(Kata)` 呈 `TODO` 红灯）
2. **动手补全**：打开 `exercise.py`，独立实现 `HardwareSpec` 有效算力/带宽/拐点、`gemm_arithmetic_intensity` 与 `predict_roofline`
3. **跑绿灯**：再次执行 `python scripts/run-labs.py --node roofline-arithmetic` 直到 100% PASS
4. **故障注入演练**：`python scripts/run-labs.py --node roofline-arithmetic --mode bugs`（复现稀疏标称误诊与 Decode 治错病）
5. **参考答案 / 基准测试**：
   - `python scripts/run-labs.py --node roofline-arithmetic --mode solution`
   - `python 03-ai-infra-basics/roofline-arithmetic/labs/benchmark.py`
