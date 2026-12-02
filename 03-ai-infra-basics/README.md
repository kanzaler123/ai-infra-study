# 阶段 3 · AI Infra 入门（AI Infra Basics）

> **阶段定位**：充分利用你的**单张 NVIDIA GPU**，从 GPU 硬件执行模型与 Roofline 算术出发，先用 Python 原生的 **Triton** 摸透算子融合，再从零拆解并亲手跑通现代 LLM 推理引擎的核心三件套（KV Cache 账本、PagedAttention 分页、Continuous Batching 调度与 vLLM/SGLang 单卡部署压测）。  
> **建议前置**：阶段 0 右支（`cpp-memory-cache → pytorch-internals → pytorch-profiler`）。

## 阶段内 DAG 拓扑（8 节点 · 3 层 · `2 → 3 → 3`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 硬件建模层 (stageOrder: 1)"]
        N1["01 · GPU 架构与存储层次<br/>gpu-architecture"]
        N2["02 · Roofline 与推理算术<br/>roofline-arithmetic"]
        N1 --> N2
    end

    subgraph R2["第 2 层 · 算子缓存层 (stageOrder: 2)"]
        N3["03 · 推理两阶段与 KV 账本<br/>kv-cache-phases"]
        N4["04 · PagedAttention 显存分页<br/>paged-attention"]
        N5["05 · Triton 算子融合入门<br/>triton-kernels"]
        N3 --> N4
    end

    subgraph R3["第 3 层 · 调度引擎层 (stageOrder: 3)"]
        N6["06 · 连续批处理与引擎调度<br/>continuous-batching"]
        N7["07 · 单卡推理引擎部署压测<br/>vllm-sglang-lab"]
        N8["08 · 端侧推理与 GGUF 卸载<br/>edge-llamacpp-gguf"]
        N6 --> N7
        N6 --> N8
    end

    N2 --> N3
    N2 --> N5
    N4 --> N6
    N5 --> N7
```

## 节点导航

1. [`gpu-architecture`](./gpu-architecture/index.md) — GPU 架构与存储层次
2. [`roofline-arithmetic`](./roofline-arithmetic/index.md) — Roofline 与推理算术
3. [`kv-cache-phases`](./kv-cache-phases/index.md) — 推理两阶段与 KV 账本
4. [`paged-attention`](./paged-attention/index.md) — PagedAttention 显存分页
5. [`triton-kernels`](./triton-kernels/index.md) — Triton 算子融合入门
6. [`continuous-batching`](./continuous-batching/index.md) — 连续批处理与引擎调度
7. [`vllm-sglang-lab`](./vllm-sglang-lab/index.md) — 单卡推理引擎部署压测
8. [`edge-llamacpp-gguf`](./edge-llamacpp-gguf/index.md) — 端侧推理与 GGUF 卸载
