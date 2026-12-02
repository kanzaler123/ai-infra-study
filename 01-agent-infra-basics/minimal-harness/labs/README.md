# Lab · 最小 Agent Harness 端到端整合 (`minimal-harness`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，确定性 Mock LLM，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node minimal-harness`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `ToolRegistry`、`BudgetGuard` 与 `MinimalAgentHarness.run`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node minimal-harness --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node minimal-harness --mode bugs`

## 实验目标
1. 将显式 FSM（`INIT → PLANNING → EXECUTING → COMPLETED / FAILED`）、`BudgetGuard`、`ToolRegistry` 与 `on_event` 事件流回调清晰解耦整合。
2. 保证工具列表按字典序稳定排序、工具异常优雅转为 Observation、步数/Token/美元费用任一超限立刻熔断。
3. 使用确定性 Mock LLM 在毫秒级完成端到端多轮闭环回归测试。
