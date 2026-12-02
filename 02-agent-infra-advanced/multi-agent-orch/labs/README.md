# Lab · 异步多 Agent Supervisor-Worker 并发编排 (`multi-agent-orch`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ `asyncio` 标准库，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node multi-agent-orch`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `SharedBudgetPool.charge` 与 `SupervisorOrchestrator.run`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node multi-agent-orch --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node multi-agent-orch --mode bugs`

## 实验目标
1. 用全局 `asyncio.Semaphore` 控制并发上限并追踪真实峰值并发度，防上游 429 限流雪崩。
2. 为每个子 Worker 分配独立局部上下文并将过程写入 `artifact_store`，杜绝上下文串扰。
3. 实现单分支 `asyncio.timeout`、协程安全共享预算池与 Quorum 部分失败优雅降级。
