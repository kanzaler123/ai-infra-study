# Lab · 控制变量 A/B 消融压测与统计门禁引擎 (`capstone-bench`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node capstone-bench` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，补全线性插值分位数 `percentile`、固定种子 `bootstrap_median_ci`、带 Warmup 剔除的 `summarize_variant`、显著性与质量回归判定 `compare_ablation` 及 Markdown 报告生成器；
  3. 反复运行 `python scripts/run-labs.py --node capstone-bench` 直到全部测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node capstone-bench --mode bugs`，观察未剔除预热尖刺、平均值掩盖 P99 长尾以及静默质量掉点三大压测失真陷阱；
  5. 参考实现位于 `solution.py`。

## 实验目标
1. 构建可直接嵌入 CI 与论文/展示站复盘的统计严谨 A/B 消融聚合器（P50/P95/P99 + 95% Bootstrap CI + 内存增量 + 质量回归门禁）。
2. 确保任何“提速 2× 但通过率暴跌”的伪优化都被自动拦截为 `BLOCK_QUALITY_REGRESSION`。
