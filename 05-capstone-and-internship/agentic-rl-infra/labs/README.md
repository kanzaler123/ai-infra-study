# Lab · 多轮 Agentic GRPO 核心引擎与严格 Observation Mask (`agentic-rl-infra`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **Red→Green 练法**：
  1. 先运行 `python scripts/run-labs.py --node agentic-rl-infra` 确认红灯（`TODO`）；
  2. 打开 `exercise.py`，实现多轮轨迹掩码构造 `build_trajectory_loss_mask`（含 Next-Token 移位对齐）、组内相对优势 `compute_group_advantages`、Schulman 非负 KL 近似以及裁剪 GRPO 损失；
  3. 反复运行 `python scripts/run-labs.py --node agentic-rl-infra` 直到全部测试转绿；
  4. 运行故障注入演练 `python scripts/run-labs.py --node agentic-rl-infra --mode bugs`，观察漏遮 Observation、Off-by-one 移位错位与朴素 KL 取负值三类致命后训练 Bug；
  5. 参考实现位于 `solution.py`。

## 实验目标
1. 精确实现多轮 `Prompt -> Assistant -> Observation -> Assistant` 的 Token 级 `loss_mask` 与 `shift_mask = raw_mask[1:]` Next-Token 对齐，零 Off-by-one 误差。
2. 实现 GRPO 组内相对优势归一化、PPO/GRPO 比率裁剪代理目标与 Schulman 非负 $k_3$ KL 惩罚。
3. 通过扰动测试验证：无论 Observation 位置上的 `logp` 发生多大剧变，GRPO 最终 Loss 严格零泄露、完全不变。
