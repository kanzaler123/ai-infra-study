# Lab · Python 异步并发调度器 (`python-asyncio`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **运行验证**：`python scripts/run-labs.py --node python-asyncio`

## 实验目标
1. 验证 `Semaphore` 并发上限控制（峰值并发绝不超过 `max_concurrency`）。
2. 验证瞬时故障自动指数退避重试与超时隔离。
3. 验证 `CancelledError` 透明向上传播，防止出现孤儿协程泄漏。

## 进阶练习
- 清空 `starter.py` 中的 `run_bounded_tasks` 实现并亲手重写，扩展至 100 并发任务并统计 P50/P95 延迟。
