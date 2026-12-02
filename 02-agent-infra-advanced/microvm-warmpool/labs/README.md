# Lab · MicroVM 预热暖池管理与冷热启动 P95 仿真 (`microvm-warmpool`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ `asyncio` 标准库，无需 `/dev/kvm` 或 Docker）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node microvm-warmpool`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `percentile`、`estimate_pool_size`、`WarmPool` 与 `run_latency_comparison`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node microvm-warmpool --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node microvm-warmpool --mode bugs`

## 实验目标
1. 实现利特尔法则水位估算与异步补池的 `WarmPool` 管理器，做到命中暖池 $O(1)$ 毫秒级分配。
2. 严守多租户安全铁律：使用过的沙箱归还即销毁（`tainted=True, destroyed=True`），绝不复用脏实例。
3. 验证突发脉冲打空暖池时的平滑冷启降级，并量化对比 Cold vs Warm 的 P95 延迟加速比。
