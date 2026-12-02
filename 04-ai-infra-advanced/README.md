# 阶段 4 · AI Infra 进阶（AI Infra Advanced）

> **阶段定位**：从单卡基础迈向工业级 AI Infra 深度——三条并行硬核支线（**CUDA 算子与 FlashAttention**、**分布式训练与 3D/MoE 并行**、**高级推理优化：Chunked Prefill/量化/投机解码**），最终汇聚到 **大规模扩展分析与 `nsys`/`ncu` 端到端剖析**。  
> **单卡友好说明**：算子、推理与剖析均在你的单张 NVIDIA GPU 真机跑完；分布式训练通过「单卡显存精确对账 + 单机多进程模拟 Ring-AllReduce/TP + 源码拆解」打穿原理，可选按需短租 1~2 小时多卡云机补一次 NCCL 实测。

## 阶段内 DAG 拓扑（12 节点 · 3 层 · `4 → 4 → 4`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 算子显存层 (stageOrder: 1)"]
        N1["01 · CUDA 归约与 GEMM<br/>cuda-gemm-opt"]
        N2["02 · 训练显存账本与 ZeRO<br/>train-memory-zero"]
        N3["03 · 分块预填充与 PD 分离<br/>chunked-pd-serving"]
        N9["04 · 训练数据管线与稳定性<br/>data-pipeline-stability"]
    end

    subgraph R2["第 2 层 · 核心算法层 (stageOrder: 2)"]
        N4["05 · FlashAttention 实现<br/>flash-attention"]
        N5["06 · 集合通信与 3D 并行<br/>nccl-3d-parallel"]
        N6["07 · 模型量化与投机解码<br/>quant-spec-decode"]
        N10["08 · Blackwell、CuTe 与 FP4<br/>blackwell-cute-fp4"]
    end

    subgraph R3["第 3 层 · 扩展剖析层 (stageOrder: 3)"]
        N7["09 · MoE 专家并行与长上下文<br/>moe-cp-scaling"]
        N8["10 · nsys/ncu 剖析与互联<br/>nsys-ncu-cluster"]
        N11["11 · 万卡网络、容错与调度<br/>cluster-net-fault-k8s"]
        N12["12 · 集群路由、LoRA 与 EPD<br/>cluster-routing-epd"]
    end

    N1 --> N4
    N1 --> N10
    N9 --> N10
    N2 --> N5
    N3 --> N6
    N4 --> N7
    N5 --> N7
    N4 --> N8
    N5 --> N8
    N6 --> N8
    N5 --> N11
    N10 --> N11
    N6 --> N12
```

## 节点导航

1. [`cuda-gemm-opt`](./cuda-gemm-opt/index.md) — CUDA 归约与 GEMM
2. [`train-memory-zero`](./train-memory-zero/index.md) — 训练显存账本与 ZeRO
3. [`chunked-pd-serving`](./chunked-pd-serving/index.md) — 分块预填充与 PD 分离
4. [`data-pipeline-stability`](./data-pipeline-stability/index.md) — 训练数据管线与稳定性
5. [`flash-attention`](./flash-attention/index.md) — FlashAttention 实现
6. [`nccl-3d-parallel`](./nccl-3d-parallel/index.md) — 集合通信与 3D 并行
7. [`quant-spec-decode`](./quant-spec-decode/index.md) — 模型量化与投机解码
8. [`blackwell-cute-fp4`](./blackwell-cute-fp4/index.md) — Blackwell、CuTe 与 FP4
9. [`moe-cp-scaling`](./moe-cp-scaling/index.md) — MoE 专家并行与长上下文
10. [`nsys-ncu-cluster`](./nsys-ncu-cluster/index.md) — nsys/ncu 剖析与互联
11. [`cluster-net-fault-k8s`](./cluster-net-fault-k8s/index.md) — 万卡网络、容错与调度
12. [`cluster-routing-epd`](./cluster-routing-epd/index.md) — 集群路由、LoRA 与 EPD
