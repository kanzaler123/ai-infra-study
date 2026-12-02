# Lab · 工具轨迹录制、离线确定性 Mock 回放与漂移诊断 (`trajectory-replay`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，完全离线零副作用）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node trajectory-replay`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `canonical_args_hash`、`TrajectoryRecorder.call`、`MockReplayEngine.replay_call` 与 `summarize_failure_taxonomy`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node trajectory-replay --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node trajectory-replay --mode bugs`

## 实验目标
1. 剔除易变元数据（`request_id` / `timestamp` / `trace_id`）并做规范化 JSON 哈希，录制不可变 `TrajectoryCassette`。
2. 实现零外部副作用的离线 `MockReplayEngine`，精准分类捕获 `STEP_MISSING`、`TOOL_DRIFT` 与 `ARGS_DRIFT`。
3. 聚合失败轨迹的 `Failure Taxonomy` 帕累托频次排行，以数据驱动根因修复。
