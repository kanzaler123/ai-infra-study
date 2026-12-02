# Lab · 零信任工具网关：风险分级、审批、限流、熔断与脱敏 (`tool-gateway`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零 API Key）
- **TDD Kata 工作流**：
  1. **红灯确认（Exercise）**：`python scripts/run-labs.py --node tool-gateway`（初始状态应为 `TODO`）
  2. **实现任务**：补全 `./exercise.py` 中标记 `# TODO(Kata)` 的 `classify_risk`、`redact_secrets`、`TokenBucket`、`SlidingWindowCircuitBreaker` 与 `ToolGateway.execute`
  3. **对照参考实现（Solution）**：`python scripts/run-labs.py --node tool-gateway --mode solution --no-record`
  4. **生产故障演练（Bugs）**：`python scripts/run-labs.py --node tool-gateway --mode bugs`

## 实验目标
1. 实现安全优先的 `READ / WRITE / DANGEROUS` 风险分级与高危 HITL 人工审批拦截。
2. 实现 $O(1)$ 令牌桶限流器与滑动时间窗三态熔断器（`CLOSED → OPEN → HALF_OPEN`）。
3. 在工具返回值与异常报错进入 LLM 上下文前执行正则密钥脱敏，并落盘完整审计日志。
