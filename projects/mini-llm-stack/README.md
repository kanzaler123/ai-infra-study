# `mini-llm-stack` — 从零手写到大模型推理/后训练引擎的渐进式集成枢纽

> **设计理念**：不要孤立地刷一个个碎片 Lab。你在 **阶段 0B → 阶段 0C → 阶段 3 → 阶段 4 → 阶段 5** 完成的每一个 Red→Green Kata，都是同一台端到端 **LLM Engine** 里的真实可插拔组件——从手写 BPE 与自动微分开始，一路演化到 PagedAttention、Continuous Batching、FlashAttention、量化投机解码、Prefix KV 协同、受限解码与 Agentic GRPO 后训练。

## 端到端数据流与模块拼接图

```mermaid
flowchart LR
    L1["Layer 1 · 模型内核 (00b)<br/>BPE + Autograd + RoPE + Transformer"] --> L2["Layer 2 · 系统底座 (00c)<br/>Cache 布局 + PyTorch + Profiler"]
    L2 --> L3["Layer 3 · 单卡推理引擎 (03)<br/>Roofline + PagedKV + Triton + Batching"]
    L3 --> L4["Layer 4 · 算子与分布式扩展 (04)<br/>GEMM + FlashAttn + ZeRO/3D + PD/Quant"]
    L4 --> L5["Layer 5 · 融合推理与后训练 (05)<br/>Prefix TTL + XGrammar + GRPO + Bench"]
```

## 五层组件映射清单（36 个核心节点）

| 层次 | 阶段目录 | 节点 `id` | 在 `mini-llm-stack` 中承担的职责 |
| :--- | :--- | :--- | :--- |
| **Layer 1 · 模型内核** | `00b-llm-from-scratch` | `linalg-prob-intuition` | 矩阵乘、Softmax 与交叉熵数值直觉底座 |
| **Layer 1 · 模型内核** | `00b-llm-from-scratch` | `micrograd-autograd` | 标量/张量动态计算图与反向传播引擎 |
| **Layer 1 · 模型内核** | `00b-llm-from-scratch` | `bpe-tokenizer` | 字节对编码（BPE）词表训练与编解码器 |
| **Layer 1 · 模型内核** | `00b-llm-from-scratch` | `self-attention-rope` | 因果自注意力与旋转位置编码（RoPE）核心 |
| **Layer 1 · 模型内核** | `00b-llm-from-scratch` | `modern-transformer` | RMSNorm + SwiGLU + GQA 现代 Decoder Block |
| **Layer 1 · 模型内核** | `00b-llm-from-scratch` | `mini-llm-train-gen` | 端到端最小 LLM 训练循环与增量采样生成 |
| **Layer 2 · 系统底座** | `00-foundations` | `cpp-memory-cache` | 行/列主序局部性与 64B Cache Line 性能规律 |
| **Layer 2 · 系统底座** | `00-foundations` | `pytorch-internals` | Stride 零拷贝视图、异步流计时与显存分配器 |
| **Layer 2 · 系统底座** | `00-foundations` | `pytorch-profiler` | Trace 瓶颈定位与 `torch.compile` 图融合 |
| **Layer 2 · 系统底座** | `00-foundations` | `torch-compile-stack` | TorchDynamo FX 图捕获、Graph Break 与 Inductor 算子融合 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `gpu-architecture` | SM / Warp / SRAM / HBM 硬件层次模型 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `roofline-arithmetic` | 算术强度拐点 $I^*$ 与算力/带宽墙定界 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `kv-cache-phases` | Prefill vs Decode 两阶段计算与 KV 显存账本 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `paged-attention` | 非连续物理块表、零碎片分配与 Copy-on-Write |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `triton-kernels` | Fused Softmax / RMSNorm GPU 融合算子 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `continuous-batching` | 迭代级调度器、动态入队、抢占与完成释放 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `vllm-sglang-lab` | 工业级引擎部署、CUDA Graph 与吞吐-延迟曲线 |
| **Layer 3 · 单卡引擎** | `03-ai-infra-basics` | `edge-llamacpp-gguf` | GGUF Q4_K/Q8_0 端侧量化、mmap 与 MoE 混合卸载 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `cuda-gemm-opt` | Shared Memory Tiled GEMM 与 Warp 归约优化 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `data-pipeline-stability` | Sequence Packing、块对角掩码、z-loss 与 Chinchilla 规划 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `flash-attention` | IO-Aware Online Softmax 分块注意力前向 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `train-memory-zero` | $16\Psi$ 静态显存账本与 ZeRO-1/2/3 分片策略 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `nccl-3d-parallel` | Ring-AllReduce 与 DP/TP/PP 3D 并行切分 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `chunked-pd-serving` | Chunked Prefill 削峰与 PD 分离调度权衡 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `quant-spec-decode` | W4A16/FP8 量化拐点与无损投机解码拒绝采样 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `blackwell-cute-fp4` | CuTe Layout/Swizzle、MXFP4 块微缩放与 Fused Linear CE |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `moe-cp-scaling` | MoE 专家并行 All-to-All 与长上下文 Ring CP |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `nsys-ncu-cluster` | `nsys`/`ncu` 反模式剖析与硬件级根因定位 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `cluster-net-fault-k8s` | Rail-Optimized Fat-Tree、SDC/NCCL 容错与 K8s Gang 调度 |
| **Layer 4 · 极致扩展** | `04-ai-infra-advanced` | `cluster-routing-epd` | Prefix-Aware 集群路由、Multi-LoRA 批合并与 EPD 分离 |
| **Layer 5 · 融合闭环** | `05-capstone-and-internship` | `agentic-prefix-kv` | 链式前缀哈希与 Continuum 工具等待期 KV TTL |
| **Layer 5 · 融合闭环** | `05-capstone-and-internship` | `constrained-decoding` | JSON Grammar FSM 位掩码与 Jump-Forward 快进 |
| **Layer 5 · 融合闭环** | `05-capstone-and-internship` | `agentic-rl-infra` | 多轮 GRPO 引擎、Observation Mask 与 Schulman KL |
| **Layer 5 · 融合闭环** | `05-capstone-and-internship` | `infra-sys-design` | 显存/Roofline/通信/集群成本定量估算引擎 |
| **Layer 5 · 融合闭环** | `05-capstone-and-internship` | `capstone-bench` | 控制变量 A/B 消融统计、Bootstrap CI 与门禁 |
| **Layer 5 · 融合闭环** | `05-capstone-and-internship` | `coding-resume-mock` | Online Softmax / LRU Prefix / 异步重试面试原语 |

## 一键校验集成状态

```bash
# 1. 快速盘点全栈 36 个模块的落盘与个人通关进度（零耗时）
python projects/mini-llm-stack/verify_stack.py

# 2. 对所有已落盘模块执行你的 exercise.py 端到端回归测试
python projects/mini-llm-stack/verify_stack.py --mode exercise

# 3. 验证所有已落盘模块的参考实现（solution.py）100% 绿灯
python projects/mini-llm-stack/verify_stack.py --mode solution

# 4. 运行全部故障注入演练（bugs.py）
python projects/mini-llm-stack/verify_stack.py --mode bugs
```
