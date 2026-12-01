# Lab · Continuous Batching 与 Chunked Prefill 迭代级调度 (`continuous-batching`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库）
- **运行验证**：`python scripts/run-labs.py --node continuous-batching`
- **对比演练**：`python 03-ai-infra-basics/continuous-batching/labs/benchmark.py`

## 实验目标
1. 验证长短混排请求下 Continuous Batching 相比 Static Batching 显著降低总迭代步数并提升槽位利用率。
2. 验证开启 Chunked Prefill 后单步最大 Token 峰值被严格压低，消除对并发 Decode 请求的 TPOT 毛刺。
