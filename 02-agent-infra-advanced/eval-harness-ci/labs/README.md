# Lab · 自动化评测基准（`pass@1` / `pass@k` / `pass^k`）与 CI 回归门禁 (`eval-harness-ci`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node eval-harness-ci`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `pass_at_k`、`pass_pow_k`、`percentile`、`EvalHarness` 与 `check_regression_gate`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node eval-harness-ci --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node eval-harness-ci --mode bugs`

## 实验目标
1. 实现无偏能力上限估计量 `pass@k` 与生产可靠性指标 `pass^k`，报表的 pass^k 使用有限样本组合数估计，调用 pass_pow_k 时传 exact_hypergeom=True。区分“高 `pass@3`、低 `pass^3`”的 Demo 幻觉。
2. 实现 L1 环境终态断言 + L2 步数/禁用工具安全策略的双层确定性评分器与多试验指标聚合。
3. 实现多维 CI 回归门禁：当 `pass^k` 退化超阈值、出现任何安全违例或成本/延迟暴涨时自动阻断合并。
