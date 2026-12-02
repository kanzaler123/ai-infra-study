# Lab · 显式状态机 Agent 控制循环 (`agent-loop-fsm`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node agent-loop-fsm`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `canonical_tool_signature` 与 `ExplicitFSMAgent.run`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node agent-loop-fsm --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node agent-loop-fsm --mode bugs`

## 实验目标
1. 不依赖黑盒框架手写显式 FSM（`INIT → THINKING → ACTING → OBSERVING → COMPLETED / FAILED`）。
2. 实现基于 `sort_keys=True` 规范化签名的重复调用死循环熔断（`spin_limit`）与最大步数上限保护（`max_steps`）。
3. 将未知工具与工具运行时异常转化为可恢复 `[ERROR]` Observation 回灌模型，并同步推送结构化事件流回调。
