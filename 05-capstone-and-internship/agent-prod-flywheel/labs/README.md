# Lab Kata · 粘性灰度路由、Shadow Replay、失败聚类飞轮与预算熔断 (`agent-prod-flywheel`)

- **硬件适配**：
  - Tier 0 (纯 Python stdlib，零外部依赖)：完整实现一致性哈希基点粘性路由 `StickyCanaryRouter`、四维自动回滚门禁 `evaluate_shadow_replay`、报错签名归一化与分流飞轮 `cluster_failed_trajectories` 以及含 Cached Input 折价的三级多租户熔断器 `TenantBudgetCircuitBreaker`。
- **文件清单**：
  - `exercise.py`：红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 验证）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：生产故障注入演练（无粘性随机灰度破坏多轮会话与 Prefix Cache + 失控重试循环缺乏预算熔断引发单租户账单雪崩）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node agent-prod-flywheel

# 2. 编辑 ./labs/exercise.py，补全全部 TODO
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node agent-prod-flywheel

# 4. 演练无粘性切流精分与多租户账单雪崩事故
python scripts/run-labs.py --node agent-prod-flywheel --mode bugs
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：一致性哈希基点分桶与单调扩量</summary>

在 `StickyCanaryRouter.route(sticky_key)` 中计算：
```python
digest = hashlib.sha256(f"{self.salt}:{sticky_key}".encode("utf-8")).hexdigest()
bucket = int(digest[:8], 16) % 10000
```
当 `bucket < self.canary_bps` 时返回 `canary`，否则返回 `baseline`。这样当 `canary_bps` 从 `500` 扩量到 `2000` 时，所有原 `[0, 500)` 的活跃会话单调保持在 Canary，绝不来回跳变！

</details>

<details>
<summary>提示 2：Shadow Replay 的 Nearest-Rank P95 与四维自动回滚</summary>

- 对长度 `n` 的升序延迟数组 `vals`，Nearest-Rank P95 索引为 `max(0, math.ceil(0.95 * n) - 1)`。
- 依次检查四项回归红线并追加对应 reason：
  1. `canary_security_violations > 0` -> `"security_regression"`
  2. `sr_delta < -max_sr_drop` -> `"success_rate_drop"`
  3. `cost_ratio > 1.0 + max_cost_increase_ratio` -> `"cost_spike"`
  4. `p95_latency_ratio > max_p95_latency_ratio` -> `"p95_latency_regression"`
- 仅当 `reasons` 为空时 `decision = "promote"`，否则 `"rollback"`。

</details>

<details>
<summary>提示 3：失败签名归一化与三级预算熔断阈值</summary>

1. `normalize_error_signature` 先 `.strip().lower()`，再用 `re.sub(r"\d+", "<N>", text)` 与压缩多余空白，把带不同数字/ID 的同根因报错合并到同一簇；依据 `failure_category` 与 `count >= min_cluster_size` 准确分流到 `security_redteam_ci` / `agentic_rl_dataset` / `eval_regression_ci` / `triage_backlog`。
2. `TenantBudgetCircuitBreaker` 计算单次成本时切记 `uncached = input_tokens - cached_input_tokens`，按百万 Token 折算后累加；`utilization >= 1.0` 跳闸 `tripped/block`，`utilization >= downgrade_threshold` 降级 `degraded/economy`，否则 `normal/primary`。

</details>
