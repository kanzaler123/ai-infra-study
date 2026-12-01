# Lab · 显式状态机 Agent 控制循环 (`agent-loop-fsm`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node agent-loop-fsm`

## 实验目标
1. 不依赖黑盒框架实现显式 FSM（`INIT → THINKING → ACTING → OBSERVING → COMPLETED / FAILED`）。
2. 验证重复工具调用死循环熔断（`spin_limit`）与最大步数上限保护。
3. 验证结构化事件流回调，供后续 OTel 追踪与回放消费。
