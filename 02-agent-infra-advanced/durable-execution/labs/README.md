# Lab · SQLite WAL 持久化执行与零重复调用恢复 (`durable-execution`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 内置 `sqlite3`）
- **运行验证**：`python scripts/run-labs.py --node durable-execution`

## 实验目标
1. 开启 SQLite `WAL` 模式记录每步状态（`STARTED → COMPLETED`）与确定性输出快照。
2. 模拟进程崩溃重启后从 Checkpoint 恢复，断言已完成副作用步骤执行次数严格为 `1`（零重复调用）。
