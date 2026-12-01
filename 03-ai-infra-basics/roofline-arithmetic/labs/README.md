# Lab · Roofline 算术强度计算与批大小拐点实测 (`roofline-arithmetic`)

- **硬件适配**：
  - Tier 0 (CPU)：跑 `test_correctness.py` 验证 H100/A100 拐点与理想/经验屋顶公式；`benchmark.py` 自动回退至 CPU 维度。
  - Tier 1/2 (NVIDIA GPU)：跑 `python benchmark.py` 扫描 `M = 1..1024`，亲眼看到 Memory-bound 斜坡段吞吐随 `M` 线性爬升直至撞上算力屋顶。
- **运行验证**：`python scripts/run-labs.py --node roofline-arithmetic`
