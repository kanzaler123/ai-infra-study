# Lab Kata · Profiler 时间线解析、同步停顿与 Graph Break 热点诊断 (`pytorch-profiler`)

- **硬件要求**：Tier 0（纯 Python，无需 GPU 即可剖析标准 Chrome/Perfetto Trace 格式）
- **文件清单**：
  - `exercise.py`：你的红→绿 TDD Kata 骨架（`merge_intervals`、`detect_sync_stalls`、`analyze_trace_timeline`、`detect_graph_break_hotspots`、`estimate_fusion_speedup`）
  - `solution.py`：参考实现（供 `--mode solution` 对照）
  - `test_correctness.py`：5 项自动化正确性测试（多流区间合并、Launch 空泡率、同步停顿识别、Graph Break 归因、HBM 融合加速比）
  - `bugs.py`：故障注入演练（未合并多流导致 >100% 虚假 GPU 利用率 + `if h.sum() > 0:` 图断裂破坏算子融合）

## Red → Green → Refactor 通关流程

```bash
# 1. 确认初始 RED [TODO]
python scripts/run-labs.py --node pytorch-profiler

# 2. 编辑 ./labs/exercise.py，补全 5 个剖析与编译分析函数
# 3. 再次运行直到 5/5 PASS（GREEN）
python scripts/run-labs.py --node pytorch-profiler

# 4. 运行故障注入演练
python scripts/run-labs.py --node pytorch-profiler --mode bugs

# 5. 对照参考答案
python scripts/run-labs.py --node pytorch-profiler --mode solution --no-record
```

## 三阶渐进提示（卡壳再点开）

<details>
<summary>提示 1：为什么计算 GPU 利用率必须先做区间合并（`merge_intervals`）？</summary>

现代训练/推理常常在 Compute Stream 和 NCCL Comm Stream 上并发跑算子，两个 Kernel 的 `[ts, ts + dur]` 在时间轴上高度重叠。如果直接 `sum(dur) / total_span`，算出来的 GPU 利用率会轻松超过 `100%`！先按起点排序并合并重叠区间，再用合并后的总覆盖时长除以 `total_span_us`，才能得到真实的设备忙碌率与空泡率。

</details>

<details>
<summary>提示 2：区分同步与异步拷贝（`cudaMemcpy` vs `cudaMemcpyAsync`）</summary>

排查隐式 CPU-GPU 同步点时，匹配 `cudaStreamSynchronize`、`cudaDeviceSynchronize`、`aten::item`、`aten::_local_scalar_dense`、`aten::nonzero`，以及**不含 `async`** 的 `cudaMemcpy`；切忌把异步 `cudaMemcpyAsync` 误判为同步停顿。

</details>

<details>
<summary>提示 3：算子融合的 HBM 流量与启动延迟模型</summary>

对于 $K$ 个连续逐元素算子、张量大小 $N$ 字节、HBM 带宽 $B$ GB/s（$= 1000 B$ Bytes/µs）：
- 未融合耗时：$T_{\text{eager}} = \frac{2KN}{1000 B} + K \cdot t_{\text{launch}}$
- 融合耗时：$T_{\text{fused}} = \frac{2N}{1000 B} + t_{\text{launch}}$
当张量足够大时，加速比逼近 $K$ 倍。

</details>
