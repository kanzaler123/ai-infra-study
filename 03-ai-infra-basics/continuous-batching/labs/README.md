# Lab Kata · Continuous Batching 与 Chunked Prefill 迭代级调度 (`continuous-batching`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node continuous-batching --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现 `run_static_batching` 与带分块预算的 `run_continuous_batching`
3. **跑绿灯**：`python scripts/run-labs.py --node continuous-batching`（验证空泡消除、分块压低单步 Token 峰值与延迟到达约束）
4. **故障注入演练**：`python scripts/run-labs.py --node continuous-batching --mode bugs`（复现长短混排木桶空泡与无分块长 Prompt 尖刺）
5. **参考答案 / 对比演练**：
   - `python scripts/run-labs.py --node continuous-batching --mode solution`
   - `python 03-ai-infra-basics/continuous-batching/labs/benchmark.py`
