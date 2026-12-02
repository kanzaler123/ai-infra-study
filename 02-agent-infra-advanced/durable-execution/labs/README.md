# Lab · SQLite WAL 持久化执行与零重复调用恢复 (`durable-execution`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 内置 `sqlite3`，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node durable-execution`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `make_idempotency_key` 与 `DurableRunEngine` 方法
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node durable-execution --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node durable-execution --mode bugs`

## 实验目标
1. 开启 SQLite `WAL` + `synchronous=FULL` 记录每步状态（`STARTED → COMPLETED`）、确定性幂等键与输出快照。
2. 模拟进程崩溃重启后从 Checkpoint 恢复，断言已完成副作用步骤执行次数严格为 `1`（零重复调用），且失败步骤不被误缓存。
3. 实现零常驻内存的 HITL 人工审批挂起（`SuspendedRunError`）与跨进程唤醒续跑。
