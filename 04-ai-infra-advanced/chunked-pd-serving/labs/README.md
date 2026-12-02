# Lab Kata · 混部 vs Chunked Prefill vs PD 分离干扰模拟器与 Goodput (`chunked-pd-serving`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，离线即可复现 Sarathi-Serve 与 DistServe/Mooncake 核心物理权衡）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node chunked-pd-serving --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `estimate_step_latency_ms`：基于 Roofline 与 KV 访存的单步延迟模型；
   - `simulate_interference`：对比 `colocated`、`chunked` 与 `pd_disagg`（含逐层异步 RDMA 流水线）在 16K 长 Prompt 注入下的 TTFT、P99 TPOT 与 KV 重读倍数；
   - `compute_goodput`：双 SLO 约束下的有效吞吐计算器。
3. **跑绿灯**：`python scripts/run-labs.py --node chunked-pd-serving`
4. **故障注入演练**：`python scripts/run-labs.py --node chunked-pd-serving --mode bugs`（复现传统混部 Generation Stall 与 Chunk 过碎 KV 二次重读反噬）
5. **参考答案**：`python scripts/run-labs.py --node chunked-pd-serving --mode solution`
