# Lab Kata · Python 异步并发调度器 (`python-asyncio`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（含 `# TODO(Kata)`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：5 项自动化正确性测试（通过 `LAB_TARGET` 切换目标）
  - `bugs.py`：真实故障注入演练（信号量内退避饥饿 + 误吞 `CancelledError`）

## Red → Green → Refactor 通关流程

```bash
# 1. 先跑一遍确认起手为 RED [TODO]
python scripts/run-labs.py --node python-asyncio

# 2. 编辑 ./labs/exercise.py，补全 run_bounded_tasks() 与 measure_event_loop_lag()
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node python-asyncio

# 4. 演练真实线上故障并观察现象
python scripts/run-labs.py --node python-asyncio --mode bugs

# 5. 参考标准答案验证
python scripts/run-labs.py --node python-asyncio --mode solution --no-record
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：Semaphore 与退避重试的嵌套顺序</summary>

一定要把 `await asyncio.sleep(backoff)` 写在 `async with sem:` **外面**！否则失败任务在空等退避期间会继续霸占信号量槽位，导致其他健康任务被迫排队饿死（`test_retry_recovers_and_releases_semaphore_during_backoff` 会专门卡住这一点）。

</details>

<details>
<summary>提示 2：精确处理 `CancelledError` 与超时</summary>

Python 3.8+ 中 `asyncio.CancelledError` 继承自 `BaseException` 而非 `Exception`，而 `asyncio.TimeoutError`（3.11 起等同内置 `TimeoutError`）继承自 `Exception`。因此写：
```python
except asyncio.CancelledError:
    raise
except Exception as exc:
    ...
```
既能重试超时与业务异常，又绝不会误吞上游取消信号。

</details>

<details>
<summary>提示 3：Event Loop Lag 探针的启动时序</summary>

在 `measure_event_loop_lag` 里，先用 `asyncio.create_task(_probe())` 启动后台探针，用 `asyncio.Event` + 一次 `await asyncio.sleep(probe_interval_s)` 确保探针已经挂入定时器队列后再 `await coro`，并在 `finally` 中通知探针退出并 `await probe_task`，避免遗留悬空任务。

</details>
