# Lab Kata · Serving 压测遥测分析与 CUDA Graph 摊销模型 (`vllm-sglang-lab`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库；无需起真实 vLLM 服务即可离线验证压测统计与 CUDA Graph 收益模型）

## Red → Green TDD Kata 流程
1. **看红灯**：`python scripts/run-labs.py --node vllm-sglang-lab --mode exercise`
2. **动手补全**：打开 `exercise.py`，独立实现：
   - `percentile`：线性插值分位数计算器；
   - `analyze_serving_traces`：从流式 Token 时间戳轨迹精确计算 TTFT/TPOT/ITL 的 P50/P95/P99、输出吞吐与双 SLO Goodput；
   - `model_cuda_graph_step`：离散 Batch 桶填充与 Eager vs CUDA Graph CPU 派发开销摊销模型。
3. **跑绿灯**：`python scripts/run-labs.py --node vllm-sglang-lab`
4. **故障注入演练**：`python scripts/run-labs.py --node vllm-sglang-lab --mode bugs`（复现“总吞吐虚高但 Goodput 归零”与“误开 `--enforce-eager` 拖垮低并发”）
5. **参考答案**：`python scripts/run-labs.py --node vllm-sglang-lab --mode solution`
