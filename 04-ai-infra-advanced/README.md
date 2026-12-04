# 阶段 4 · AI Infra 进阶（AI Infra Advanced: Kernels, Distributed Training & Cluster Serving）

> **阶段定位（能力区间 `70 → 85`）**：AI Infra 体系中最硬核的工业级深水区——沿着三条并行的顶薪核心能力线推进：**① 底层算子与现代硬件（CUDA GEMM → FlashAttention → Blackwell CuTe & MXFP4）**、**② 大规模分布式训练与稳定性（训练显存账本与 ZeRO → 数据管线与稳定性 → 集合通信与 3D 并行 → MoE EP & 长上下文 CP → 万卡网络/容错/K8s Gang 调度）**、**③ 生产级推理集群优化（Chunked Prefill & PD 分离 → W4A16/FP8 量化与投机解码 → `nsys`/`ncu` 硬件级剖析 → 集群 Prefix 路由、Multi-LoRA 与多模态 EPD）**，构成 [`projects/mini-llm-stack/`](../projects/mini-llm-stack/README.md) 的 **Layer 4 极致扩展**。

---

## 一、阶段学习目标与核心工程能力

完成本阶段 12 个深度节点后，你将具备大厂核心 AI Infra（算子团队 / 训练引擎团队 / 推理引擎与集群调度团队）所需的 Staff 级系统建模与调优视野：

1. **极致算子与前沿架构（Ampere → Hopper → Blackwell）**：手写消除 Shared Memory Bank Conflict 的 CUDA 并行归约与 Tiled GEMM；从零推导 Online Softmax 并实现 IO-Aware FlashAttention Forward；掌握 CUTLASS **CuTe** Layout/Swizzle 抽象、**MXFP4/NVFP4** 块级微缩放量化与 Fused Linear Cross-Entropy；
2. **千卡/万卡分布式训练与集群容错**：精确对账 $16\Psi$ 静态显存与激活重计算，手推 ZeRO-1/2/3 与 FSDP2 显存/通信账本；打通 Sequence Packing + 块对角掩码 + z-loss 防 Loss Spike；单机多进程手写 Ring-AllReduce 与 Megatron TP 线性层；定量分析 DeepSeek-V3 MoE EP/DualPipe 与 Ring/Ulysses Context Parallelism；掌握 Rail-Optimized Fat-Tree 网络拓扑、GPU 静默数据损坏（SDC）/ NCCL 超时诊断、异步检查点与 Kubernetes Gang Scheduling；
3. **高吞吐低延迟集群推理工程**：量化剖析 Chunked Prefill（Sarathi-Serve）消除长 Prompt 尾延迟毛刺与 PD 分离（DistServe / Mooncake）Goodput 拐点；定位 W4A16（AWQ）/ FP8 量化反量化拐点并手写数学严格无损的投机解码拒绝采样；设计 Bounded-Load Prefix-Aware 路由、Multi-LoRA 批合并（S-LoRA）与多模态 EPD（Encode-Prefill-Decode）弹性分离集群；
4. **硬件级性能剖析闭环**：熟练使用 Nsight Systems（`nsys`）与 Nsight Compute（`ncu`）抓取并根治 Kernel Launch 空泡、非合并访存、Occupancy 受限与通信暴露 4 大性能反模式。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：完成 [`03-ai-infra-basics`](../03-ai-infra-basics/README.md)（全部 8 节点），尤其是 `gpu-architecture`、`roofline-arithmetic`、`triton-kernels` 与 `continuous-batching`。
- **单卡/无卡友好设计（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（12/12 核心 Kata 全覆盖）**：本阶段全部 12 个节点的 Red→Green TDD Kata（Tiled GEMM 访存仿真、Online Softmax 分块等价、ZeRO/3D/MoE 显存与通信仿真、Ring-AllReduce / Megatron TP 单机多进程对齐、Sequence Packing 块对角掩码、CuTe Layout/Swizzle & MXFP4、投机解码拒绝采样、Fat-Tree 延迟 & Gang 调度器、Prefix-Aware 路由 & EPD 规划器）均可在纯 CPU 零显卡秒级通关！
  - **Tier 1 · 单张消费级 NVIDIA GPU（RTX 3090/4090，推荐）**：真机跑 CUDA 归约/GEMM（或在线 **LeetGPU**）、Triton FlashAttention、120M–300M 训练显存对账、Chunked Prefill 消融、W4A16 拐点实测、0.5B+3B 投机解码与 `nsys`/`ncu` 4 大反模式剖析。
  - **Tier 2–3 · 云端单卡/多卡 A100/H100（按需短租 1–2 小时）**：先在本地 Tier 0/1 跑绿全部 Kata，再按小时短租云端 Hopper/Blackwell 机器集中验证 FP8/FP4 吞吐、多卡真实 NCCL AllReduce 与 32K+ 长上下文实测。

---

## 三、阶段内 DAG 拓扑（12 节点 · 3 层 · `4 → 4 → 4`）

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

### 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 算子显存 | 1 | [`cuda-gemm-opt`](./cuda-gemm-opt/index.md) | CUDA 归约与 GEMM | `[]` | 在单卡/LeetGPU 完成 CUDA 并行归约与 Shared Memory Tiled GEMM，消除 Bank Conflict 并测 GFLOPS |
| 1 · 算子显存 | 2 | [`train-memory-zero`](./train-memory-zero/index.md) | 训练显存账本与 ZeRO | `[]` | 单卡实测 FP32/BF16+AdamW/重计算显存峰值并精确对账，推导出 ZeRO-1/2/3 显存与通信公式 |
| 1 · 算子显存 | 3 | [`chunked-pd-serving`](./chunked-pd-serving/index.md) | 分块预填充与 PD 分离 | `[]` | 拆解 Sarathi-Serve/DistServe 原理，在单卡实测长 Prompt 混合负载下 Chunked Prefill 对 TPOT 的改善 |
| 1 · 算子显存 | 4 | [`data-pipeline-stability`](./data-pipeline-stability/index.md) | 训练数据管线与稳定性 | `[]` | 实现 Sequence Packing 与跨文档块对角因果掩码、Loss Spike/z-loss 检测及 Chinchilla 算力规划器 |
| 2 · 核心算法 | 1 | [`flash-attention`](./flash-attention/index.md) | FlashAttention 实现 | `[cuda-gemm-opt]` | 推导 Online Softmax 并用 Triton 实现简化版 FlashAttention Forward，实测长序列显存与速度优势 |
| 2 · 核心算法 | 2 | [`nccl-3d-parallel`](./nccl-3d-parallel/index.md) | 集合通信与 3D 并行 | `[train-memory-zero]` | 单机多进程手写 Ring-AllReduce 与 Megatron TP 线性层并对齐梯度，写齐 DP/TP/PP 通信计算器 |
| 2 · 核心算法 | 3 | [`quant-spec-decode`](./quant-spec-decode/index.md) | 模型量化与投机解码 | `[chunked-pd-serving]` | 单卡实测 W4A16(AWQ)/FP8 量化在不同 batch 下的收益拐点，并手写拒绝采样验证投机解码无损性 |
| 2 · 核心算法 | 4 | [`blackwell-cute-fp4`](./blackwell-cute-fp4/index.md) | Blackwell、CuTe 与 FP4 | `[cuda-gemm-opt, data-pipeline-stability]` | 实现 CuTe Layout 坐标映射与 Swizzle、MXFP4/NVFP4 块级微缩放量化及 Fused Linear CE 省显存验证 |
| 3 · 扩展剖析 | 1 | [`moe-cp-scaling`](./moe-cp-scaling/index.md) | MoE 专家并行与长上下文 | `[flash-attention, nccl-3d-parallel]` | 拆解 Ring Attention/Ulysses CP 与 DeepSeek-V3 MoE EP/DualPipe 通信掩盖，完成量化成本分析笔记 |
| 3 · 扩展剖析 | 2 | [`nsys-ncu-cluster`](./nsys-ncu-cluster/index.md) | `nsys`/`ncu` 剖析与互联 | `[flash-attention, nccl-3d-parallel, quant-spec-decode]` | 单卡注入 4 类典型性能反模式并用 `nsys`/`ncu` 逐一抓取定位与修复，输出完整优化前后对照表 |
| 3 · 扩展剖析 | 3 | [`cluster-net-fault-k8s`](./cluster-net-fault-k8s/index.md) | 万卡网络、容错与调度 | `[nccl-3d-parallel, blackwell-cute-fp4]` | 实现 Rail-Optimized Fat-Tree 拓扑延迟模拟、GPU SDC/NCCL 故障诊断、异步检查点与 K8s Gang 调度器 |
| 3 · 扩展剖析 | 4 | [`cluster-routing-epd`](./cluster-routing-epd/index.md) | 集群路由、LoRA 与 EPD | `[quant-spec-decode]` | 实现 Bounded-Load Prefix-Aware 路由器、Multi-LoRA 批合并计算及多模态 EPD 分离扩缩容规划器 |

---

## 四、建议学习节奏（按职业方向聚焦 vs 全栈深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 方向定向版** | 冲刺特定细分岗（推理 / 训练 / 算子三选一主攻） | **2.5–3 周**（每天 2 小时） | **主攻推理岗**：`chunked-pd-serving → quant-spec-decode → cluster-routing-epd → flash-attention → nsys-ncu-cluster`；**主攻训练岗**：`train-memory-zero → data-pipeline-stability → nccl-3d-parallel → moe-cp-scaling → cluster-net-fault-k8s`；**主攻算子岗**：`cuda-gemm-opt → flash-attention → blackwell-cute-fp4 → nsys-ncu-cluster` |
| **Deep-Dive 全栈深潜版** | 立志打穿训练 × 推理 × 算子 × 集群的完整 AI Infra 体系 | **5–6 周**（每天 2 小时） | 按三层自上而下推进（每周 2 个节点），精读全部 12 篇七大支柱专著章节，结合 Study Studio 4.0 中的 Online Softmax、ZeRO/4D 显存、DualPipe+MoE、W4A16/投机解码与 PD/EPD 模拟器 + 18 类定量速算，全部 12 套 Kata 与 `bugs.py` 全绿通关 |

```bash
# 阶段 4 一键验证全部 12 套 Kata、故障复现与参考实现
python scripts/run-labs.py --stage 04-ai-infra-advanced
python scripts/run-labs.py --stage 04-ai-infra-advanced --mode bugs --no-record
python scripts/run-labs.py --stage 04-ai-infra-advanced --mode solution --no-record
```

---

## 五、本阶段融通的标杆开源仓库与顶会论文

| 方向 | 标杆开源仓库 | 对应核心论文（详见 [`papers/README.md`](../papers/README.md)） | 对应节点 |
| :--- | :--- | :--- | :--- |
| **算子与前沿架构** | [`siboehm/SGEMM_CUDA`](https://github.com/siboehm/SGEMM_CUDA) · [`Dao-AILab/flash-attention`](https://github.com/Dao-AILab/flash-attention) · [`NVIDIA/cutlass`](https://github.com/NVIDIA/cutlass) · [`deepseek-ai/DeepGEMM`](https://github.com/deepseek-ai/DeepGEMM) · [`HazyResearch/thunderkittens`](https://github.com/HazyResearch/thunderkittens) | **FlashAttention-1/2/3**（NeurIPS '22 / ICLR '24 / NeurIPS '24）· **ThunderKittens**（ICLR '25）· **OCP MXFP4 / Blackwell tcgen05** | `cuda-gemm-opt`、`flash-attention`、`blackwell-cute-fp4` |
| **分布式训练与稳定性** | [`pytorch/torchtitan`](https://github.com/pytorch/torchtitan) · [`NVIDIA/Megatron-LM`](https://github.com/NVIDIA/Megatron-LM) · [`jax-ml/scaling-book`](https://github.com/jax-ml/scaling-book) · **HF *Ultra-Scale Playbook*** · [`huggingface/datatrove`](https://github.com/huggingface/datatrove) · [`deepseek-ai/DeepEP`](https://github.com/deepseek-ai/DeepEP) · [`volcano-sh/volcano`](https://github.com/volcano-sh/volcano) | **ZeRO**（SC '20）· **Megatron-LM**（SC '21 / MLSys '23）· **Ring Attention**（ICLR '24）· **DeepSeek-V3 / DualPipe / NSA**（2025）· **Chinchilla** · **Meta Llama 3 Herd of Models（万卡故障率与容错）** | `train-memory-zero`、`data-pipeline-stability`、`nccl-3d-parallel`、`moe-cp-scaling`、`cluster-net-fault-k8s` |
| **推理优化与集群路由** | [`NVIDIA/TensorRT-LLM`](https://github.com/NVIDIA/TensorRT-LLM) · [`pytorch/ao`](https://github.com/pytorch/ao) · [`SafeAILab/EAGLE`](https://github.com/SafeAILab/EAGLE) · [`ai-dynamo/dynamo`](https://github.com/ai-dynamo/dynamo) · [`llm-d/llm-d`](https://github.com/llm-d/llm-d) · [`kvcache-ai/Mooncake`](https://github.com/kvcache-ai/Mooncake) | **Sarathi-Serve**（OSDI '24）· **DistServe**（OSDI '24）· **AWQ**（MLSys '24）· **SmoothQuant**（ICML '23）· **Speculative Decoding**（ICML '23）· **EAGLE-3**（NeurIPS '25）· **S-LoRA** | `chunked-pd-serving`、`quant-spec-decode`、`nsys-ncu-cluster`、`cluster-routing-epd` |

---

## 六、阶段结业验收标准与下游衔接

### 结业验收清单（满足全部 4 项即可进军 Stage 5 终极融合与大厂面试冲刺）

- [ ] **12/12 TDD Kata 全绿**：`python scripts/run-labs.py --stage 04-ai-infra-advanced` 全部 12 个节点 `[PASS]`，且完成全部 `bugs.py` 故障注入演练；
- [ ] **定量账本闭卷通杀**：能独立推算 ① 70B 模型 BF16+AdamW 的 $16\Psi$ 静态显存及 ZeRO-1/2/3 与 TP 切分后单卡占用；② Ring-AllReduce 的 $2\frac{N-1}{N}M$ 通信量与带宽边界；③ W4A16 量化在何时从“省带宽加速”反转为“反量化 Compute-Bound 变慢”；④ 投机解码接受率 $\alpha$ 与草稿步长 $\gamma$ 对应的期望加速比；⑤ MoE 单专家有效 Batch 衰减公式；
- [ ] **Staff 级故障与架构答辩过关**：在 Study Studio 4.0 闭卷费曼考官中，能清晰回答 Online Softmax 重标定公式、为什么 Sequence Packing 不加块对角掩码会导致跨文档语义污染、为什么 TP 绝不跨机而 PP/DP 跨机、以及为何集群 Prefix-Aware 路由必须带 Bounded-Load 防止热点打垮单机；
- [ ] **集成枢纽 Layer 4 点亮**：运行 `python projects/mini-llm-stack/verify_stack.py`，确认 Layer 4（极致扩展）12/12 模块全部绿灯。

### 下游衔接

- **终极汇合 [`05-capstone-and-internship`](../05-capstone-and-internship/README.md)**：把你掌握的分布式推理、量化、算子与集群路由能力，与 Agent Infra 的长对话上下文、沙箱和评测系统融合，攻克 2025–2026 最具护城河的交叉专题（Prefix KV 协同、XGrammar 受限解码、Agentic RL 与灰度数据飞轮），完成可公开压测验证的简历级 Capstone！
