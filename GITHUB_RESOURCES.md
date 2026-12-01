# GitHub 开源学习与复现资源总库（已融通进六阶段学习体系）

> **融通说明**：本页收录的全部 **开源系统书、名校公开课、教学级从零实现仓库、生产级标杆源码与刷题面试平台**，现已**去重拆解并深度融通**进 **阶段 0 → 阶段 5 共 43 个学习节点的 `§4 融通精讲`** 中。  
> **用法**：日常学习只需沿着左侧 **六阶段学习地图（DAG）** 顺序推进，在每个节点内直接阅读统一精讲、源码拆解与关联论文；本页仅作为**跨阶段溯源速查表**，点击最右列节点链接可一键直达对应学习台。

---

## 一、综合 AI Infra 路线图、开源书与知识索引（全阶段融通）

| 仓库 / 平台 | 推荐度 | 定位与已融通的核心精华 | 适合阶段 | 已融通节点 |
| :--- | :---: | :--- | :---: | :--- |
| [bojieli/ai-infra-book](https://github.com/bojieli/ai-infra-book) | ★ 首选 | 开源书《深入理解 AI Infra：量化分析与系统设计》，第一性定量算术讲透训练/推理/MoE/DeepSeek 架构 | 阶段 3~5 | [`cpp-memory-cache`](./00-foundations/cpp-memory-cache/index.md) / [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) / [`roofline-arithmetic`](./03-ai-infra-basics/roofline-arithmetic/index.md) / [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) / [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) / [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) / [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) / [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) / [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) |
| [jax-ml/scaling-book](https://github.com/jax-ml/scaling-book) | ★ 首选 | Google DeepMind *How to Scale Your Model*，Roofline、临界 Batch Size、显存/通信临界点与 3D/MoE 并行推导天花板 | 阶段 3~5 | [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) / [`roofline-arithmetic`](./03-ai-infra-basics/roofline-arithmetic/index.md) / [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) / [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) / [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) / [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) / [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) |
| [Hugging Face *The Ultra-Scale Playbook*](https://huggingface.co/spaces/nanotron/ultrascale-playbook) | ★ 首选 | 现代 GPU 集群大模型训练全攻略，图解 DDP/ZeRO/FSDP2/TP/SP/PP/CP/EP 与通信计算重叠剖析 | 阶段 4 | [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) / [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) / [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) / [`nsys-ncu-cluster`](./04-ai-infra-advanced/nsys-ncu-cluster/index.md) |
| [HuaizhengZhang/AI-Infra-from-Zero-to-Hero](https://github.com/HuaizhengZhang/AI-Infra-from-Zero-to-Hero) | 推荐 | 系统整理的 Awesome MLSys 资料库，覆盖编译、算子、训练/推理系统与大厂集群生产实践 | 阶段 3~5 | [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`nsys-ncu-cluster`](./04-ai-infra-advanced/nsys-ncu-cluster/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) / [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) |
| [romitjain/awesome-llm-systems](https://github.com/romitjain/awesome-llm-systems) | 推荐 | 聚焦 LLM 底层系统基础（算术强度、显存/算力墙、量化、推理加速）的精炼清单 | 阶段 3~4 | [`roofline-arithmetic`](./03-ai-infra-basics/roofline-arithmetic/index.md) / [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) / [`quant-spec-decode`](./04-ai-infra-advanced/quant-spec-decode/index.md) |
| [TreeAI-Lab/Awesome-KV-Cache-Management](https://github.com/TreeAI-Lab/Awesome-KV-Cache-Management) | 推荐 | 持续追踪最新 KV Cache 压缩、驱逐、量化、卸载、共享与调度顶会论文（含 2025–2026 前沿） | 阶段 3~5 | [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) / [`paged-attention`](./03-ai-infra-basics/paged-attention/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) |
| [ai-infra-curriculum/ai-infra-engineer-learning](https://github.com/ai-infra-curriculum/ai-infra-engineer-learning) | 参考 | 面向工程落地的 AI Infra 工程师课程大纲（GPU 优化、部署、SLO 压测与成本扩展） | 阶段 3~5 | [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) / [`capstone-bench`](./05-capstone-and-internship/capstone-bench/index.md) |
| [lishichengyan/awesome-ai-infra](https://github.com/lishichengyan/awesome-ai-infra) | 参考 | 中文学习日志与工具导航，包含 Continuous Batching、Chunked Prefill、TTFT/ITL 调优笔记 | 阶段 3~4 | [`continuous-batching`](./03-ai-infra-basics/continuous-batching/index.md) / [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) |

---

## 二、顶级名校公开课与可执行作业仓库

| 课程 / 仓库 | 推荐度 | 核心亮点（核心脉络与作业思路已融通进对应节点） | 适合阶段 | 已融通节点 |
| :--- | :---: | :--- | :---: | :--- |
| [stanford-cs336/lectures](https://github.com/stanford-cs336/lectures) & [QihongRuan/stanford-cs336-notes](https://github.com/QihongRuan/stanford-cs336-notes) | ★ 必追 | **Stanford CS336（Language Modeling from Scratch）**——现代 AI Infra 黄金标杆课：手写 BPE/Transformer、Triton FlashAttention-2、分布式并行、Scaling Laws 与 Profiling | 阶段 0, 3, 4 | [`pytorch-internals`](./00-foundations/pytorch-internals/index.md) / [`pytorch-profiler`](./00-foundations/pytorch-profiler/index.md) / [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) / [`roofline-arithmetic`](./03-ai-infra-basics/roofline-arithmetic/index.md) / [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) / [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) / [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) / [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) |
| **MIT 6.5940** ([EfficientML.ai](https://hanlab.mit.edu/courses/2024-fall-65940), Song Han) | ★ 必追 | 量化（GPTQ/AWQ/SmoothQuant/FP8）、剪枝、KV 压缩、投机解码与高效 LLM 部署最系统公开课 | 阶段 3~4 | [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) / [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`quant-spec-decode`](./04-ai-infra-advanced/quant-spec-decode/index.md) |
| **CMU 10-414 / 714** ([dlsyscourse.org](https://dlsyscourse.org/), *Deep Learning Systems*) | 推荐 | Zico Kolter & Tianqi Chen 授课，从零手写深度学习框架 *Needle*（C++ Strided NDArray + Autograd + CUDA 后端） | 阶段 0, 4 | [`cpp-memory-cache`](./00-foundations/cpp-memory-cache/index.md) / [`pytorch-internals`](./00-foundations/pytorch-internals/index.md) / [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) |
| **GPU MODE** ([gpu-mode/lectures](https://github.com/gpu-mode/lectures)) | ★ 必追 | 全球最硬核 GPU 编程与 Kernel 优化社区公开课（PyTorch Profiler、Triton、CUDA、CUTLASS/CuTe、Nsight 实战） | 阶段 0, 3~5 | [`pytorch-internals`](./00-foundations/pytorch-internals/index.md) / [`pytorch-profiler`](./00-foundations/pytorch-profiler/index.md) / [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) / [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) / [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) / [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) / [`nsys-ncu-cluster`](./04-ai-infra-advanced/nsys-ncu-cluster/index.md) / [`capstone-bench`](./05-capstone-and-internship/capstone-bench/index.md) |

---

## 三、GPU / Triton / CUDA 手写算子与刷题仓库（阶段 0, 3, 4）

| 仓库 / 平台 | 推荐度 | 定位与已融通要点 | 已融通节点 |
| :--- | :---: | :--- | :--- |
| [srush/triton-puzzles](https://github.com/srush/triton-puzzles) | ★ 首选 | 交互式 Triton 谜题闯关：从指针加载、2D 分块、归约一路通关到 FlashAttention | [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) |
| [vukrosic/gpu-kernels-from-scratch](https://github.com/vukrosic/gpu-kernels-from-scratch) | ★ 首选 | 手把手 Triton 算子教程：Vector Add → Fused Softmax → RMSNorm → Tiled MatMul → FlashAttention | [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) / [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) |
| [srush/gpu-puzzles](https://github.com/srush/gpu-puzzles) & [srush/Tensor-Puzzles](https://github.com/srush/Tensor-Puzzles) | 推荐 | 图形化建立 GPU 线程块直觉 + 张量广播/Stride 零拷贝视图肌肉记忆 | [`cpp-memory-cache`](./00-foundations/cpp-memory-cache/index.md) / [`pytorch-internals`](./00-foundations/pytorch-internals/index.md) / [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) |
| [siboehm/SGEMM_CUDA](https://github.com/siboehm/SGEMM_CUDA) | ★ 首选 | Simon Boehm 经典 CUDA GEMM 优化阶梯代码（10 个渐进版本逼近 cuBLAS） | [`cpp-memory-cache`](./00-foundations/cpp-memory-cache/index.md) / [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) |
| [**LeetGPU**](https://leetgpu.com) | ★ 刷题 | “GPU 版 LeetCode”，直接在线写 CUDA/Triton 并在真卡跑正确性与吞吐排行 | [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) / [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) / [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) |
| [Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention) | ★ 精读 | FlashAttention-1/2/3 官方源码，配合论文精读 Tiling、Warp Specialization 与异步流水线 | [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) |
| [deepseek-ai/DeepGEMM](https://github.com/deepseek-ai/DeepGEMM) & [deepseek-ai/FlashMLA](https://github.com/deepseek-ai/FlashMLA) | 前沿精读 | DeepSeek 开源周力作：`DeepGEMM` 核心仅 ~300 行 JIT FP8 GEMM；`FlashMLA` 极致优化低秩潜向量解码 | [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) / [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) |
| [HazyResearch/thunderkittens](https://github.com/HazyResearch/thunderkittens) | 前沿拓展 | 极简 Tile-centric GPU Kernel 编写框架，对比 CUTLASS 的现代抽象思路 | [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) |

---

## 四、大模型推理引擎：千行极简版 → 工业级源码（阶段 3~5）

| 仓库 | 推荐度 | 定位与已融通源码路径 | 已融通节点 |
| :--- | :---: | :--- | :--- |
| [GeeeekExplorer/nano-vllm](https://github.com/GeeeekExplorer/nano-vllm) | ★ 第一本源码 | **~1,200 行纯 Python 还原 vLLM 核心**（PagedAttention、`BlockManager`、Continuous Batching、Prefix Caching、CUDA Graph） | [`paged-attention`](./03-ai-infra-basics/paged-attention/index.md) / [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) / [`continuous-batching`](./03-ai-infra-basics/continuous-batching/index.md) |
| [sgl-project/mini-sglang](https://github.com/sgl-project/mini-sglang) | ★ 第二本源码 | **LMSYS 官方 ~5,000 行教学版 SGLang**，完整拆解 RadixAttention、Chunked Prefill、1-Step Overlap Scheduling 与 TP | [`continuous-batching`](./03-ai-infra-basics/continuous-batching/index.md) / [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) |
| [0xA1M/tiny-inference](https://github.com/0xA1M/tiny-inference) | 推荐 Lab | 循序渐进搭建与压测 LLM 推理基础设施（vLLM、KV Cache、指标与基准测试）的实战实验库 | [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`capstone-bench`](./05-capstone-and-internship/capstone-bench/index.md) |
| [vllm-project/vllm](https://github.com/vllm-project/vllm) & [sgl-project/sglang](https://github.com/sgl-project/sglang) | 生产对照 | 两大工业级主力引擎：异步前端解耦、V1/Radix 调度内核、CUDA Graph、Prefix Caching 与 PD 分离生产源码 | [`python-asyncio`](./00-foundations/python-asyncio/index.md) / [`network-sse-rpc`](./00-foundations/network-sse-rpc/index.md) / [`pytorch-profiler`](./00-foundations/pytorch-profiler/index.md) / [`paged-attention`](./03-ai-infra-basics/paged-attention/index.md) / [`continuous-batching`](./03-ai-infra-basics/continuous-batching/index.md) / [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) / [`constrained-decoding`](./05-capstone-and-internship/constrained-decoding/index.md) |
| [flashinfer-ai/flashinfer](https://github.com/flashinfer-ai/flashinfer) | 前沿内核 | MLSys '25 统一块稀疏 Attention 引擎（Paged/Ragged/Cascade Attention），已被 vLLM/SGLang 广泛集成 | [`paged-attention`](./03-ai-infra-basics/paged-attention/index.md) / [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) / [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) |
| [mlc-ai/xgrammar](https://github.com/mlc-ai/xgrammar) & [dottxt-ai/outlines](https://github.com/dottxt-ai/outlines) | ★ 首选 | 高速语法受限解码引擎（上下文无关掩码预处理 + CFG 持久栈 + CPU-GPU 异步重叠） | [`structured-tool-call`](./01-agent-infra-basics/structured-tool-call/index.md) / [`constrained-decoding`](./05-capstone-and-internship/constrained-decoding/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| [SafeAILab/EAGLE](https://github.com/SafeAILab/EAGLE) | 前沿复现 | EAGLE / EAGLE-3 投机解码官方仓库（多层特征融合 + 树状验证，单卡极易复现加速比实验） | [`quant-spec-decode`](./04-ai-infra-advanced/quant-spec-decode/index.md) |

---

## 五、分布式 KV 池化 & Agentic Serving 前沿交叉（阶段 5）

| 仓库 | 推荐度 | 核心价值与已融通复现方向 | 已融通节点 |
| :--- | :---: | :--- | :--- |
| [Hanchenli/vllm-continuum](https://github.com/Hanchenli/vllm-continuum) | ★ 2026 前沿 | PVLDB '26 *Continuum* 官方代码（基于 vLLM 实现多轮 Agent KV Cache TTL 保活与程序级调度） | [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| [LMCache/LMCache](https://github.com/LMCache/LMCache) | ★ 首选 | 企业级多级 KV Cache 卸载与跨实例共享层（GPU → Host DRAM → NVMe，直接无缝挂 vLLM 做单卡实验） | [`linux-process-mem`](./00-foundations/linux-process-mem/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| [YaoJiayi/CacheBlend](https://github.com/YaoJiayi/CacheBlend) | ★ EuroSys 最佳 | 非前缀 RAG Chunk 的预计算 KV 动态融合与 Top-15% 选择性重算官方实现 | [`hybrid-memory`](./01-agent-infra-basics/hybrid-memory/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) |
| [kvcache-ai/Mooncake](https://github.com/kvcache-ai/Mooncake) | ★ FAST '25 | 月之暗面开源的分布式 KV 存储池、以 KVCache 为中心的 PD 分离架构与 GPUDirect RDMA 传输引擎 | [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) / [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) |
| [microsoft/ParrotServe](https://github.com/microsoft/ParrotServe) | OSDI '24 | 面向多 Agent 应用语义变量感知的推理调度与共享前缀引擎 | [`multi-agent-orch`](./02-agent-infra-advanced/multi-agent-orch/index.md) / [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) |

---

## 六、分布式训练与 Agentic RL 基础设施（阶段 4~5）

| 仓库 | 推荐度 | 核心价值与已融通源码机制 | 已融通节点 |
| :--- | :---: | :--- | :--- |
| [NVIDIA/Megatron-LM](https://github.com/NVIDIA/Megatron-LM) & [deepspeedai/Megatron-DeepSpeed](https://github.com/deepspeedai/Megatron-DeepSpeed) | 工业标杆 | ZeRO-1/2/3、3D/MoE 并行、1F1B/Interleaved PP、Sequence Parallelism 与 ZigZag CP 权威源码 | [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) / [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) / [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) |
| [deepseek-ai/DeepEP](https://github.com/deepseek-ai/DeepEP) & [deepseek-ai/open-infra-index](https://github.com/deepseek-ai/open-infra-index) | ★ 2025 前沿 | 首个开源 MoE Expert Parallelism All-to-All 通信库（NVLink + RDMA/IBGDA + FP8 Dispatch）与 DualPipe 双向调度索引 | [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) / [`nsys-ncu-cluster`](./04-ai-infra-advanced/nsys-ncu-cluster/index.md) |
| [volcengine/verl](https://github.com/volcengine/verl) | ★ 首选 | EuroSys '25 *HybridFlow* 官方实现，单/多控制器混合编程模型 + 3D-HybridEngine 权重重切分 + vLLM/SGLang 生态 | [`agentic-rl-infra`](./05-capstone-and-internship/agentic-rl-infra/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| [inclusionAI/AReaL](https://github.com/inclusionAI/AReaL) | ★ 2025 前沿 | 蚂蚁/清华开源的大规模全异步推理/代码 RL 训练系统，可中断 Rollout + Staleness 裁剪专治长尾气泡 | [`agentic-rl-infra`](./05-capstone-and-internship/agentic-rl-infra/index.md) |
| [OpenRLHF/OpenRLHF](https://github.com/OpenRLHF/OpenRLHF) & [AgentR1/Agent-R1](https://github.com/AgentR1/Agent-R1) | 推荐对照 | Ray + vLLM 模块化多轮工具 Agentic RL、Observation Loss Masking 与步骤级轨迹训练参考 | [`agentic-rl-infra`](./05-capstone-and-internship/agentic-rl-infra/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |

---

## 七、Agent Infra 工程栈：Harness、MCP、沙箱、观测与评测（阶段 0~2）

| 分类 | 仓库 | 推荐度 | 已融通的核心机制 | 已融通节点 |
| :--- | :--- | :---: | :--- | :--- |
| **极简 Harness** | [shareAI-lab/learn-claude-code](https://github.com/shareAI-lab/learn-claude-code) | ★ 首选 | 从 0 到 1 渐进式手写 nano-Claude Code（显式循环、工具派发、上下文编译、边界与轨迹） | [`agent-loop-fsm`](./01-agent-infra-basics/agent-loop-fsm/index.md) / [`context-compiler`](./01-agent-infra-basics/context-compiler/index.md) / [`minimal-harness`](./01-agent-infra-basics/minimal-harness/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| **极简 Coding Agent** | [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | ★ 首选 | **~100 行纯 Python + Bash 沙箱**拿下 SWE-bench Verified >74%，极致克制的 Harness 哲学 | [`minimal-harness`](./01-agent-infra-basics/minimal-harness/index.md) / [`eval-harness-ci`](./02-agent-infra-advanced/eval-harness-ci/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| **全功能平台** | [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | 生产对照 | 事件流驱动运行时、容器远程执行 SDK、进程组清理与 32+ 并发 SWE-bench 评测调度 | [`linux-process-mem`](./00-foundations/linux-process-mem/index.md) / [`minimal-harness`](./01-agent-infra-basics/minimal-harness/index.md) / [`container-sandbox`](./02-agent-infra-advanced/container-sandbox/index.md) / [`multi-agent-orch`](./02-agent-infra-advanced/multi-agent-orch/index.md) |
| **状态图与持久化** | [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) & [temporalio/sdk-python](https://github.com/temporalio/sdk-python) | ★ 必看 | Checkpointer 表结构、Interrupt/Resume、Time-Travel 分叉与 Workflow 确定性 Replay 模型 | [`python-asyncio`](./00-foundations/python-asyncio/index.md) / [`durable-execution`](./02-agent-infra-advanced/durable-execution/index.md) / [`multi-agent-orch`](./02-agent-infra-advanced/multi-agent-orch/index.md) / [`trajectory-replay`](./02-agent-infra-advanced/trajectory-replay/index.md) |
| **MCP 协议** | [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) & [modelcontextprotocol/servers](https://github.com/modelcontextprotocol/servers) | ★ 必看 | `client/stdio`、`streamable_http`、`server/lowlevel` JSON-RPC 帧处理、anyio 并发取消与工具安全边界 | [`python-asyncio`](./00-foundations/python-asyncio/index.md) / [`network-sse-rpc`](./00-foundations/network-sse-rpc/index.md) / [`mcp-protocol`](./01-agent-infra-basics/mcp-protocol/index.md) / [`tool-gateway`](./01-agent-infra-basics/tool-gateway/index.md) |
| **安全沙箱** | [firecracker-microvm/firecracker](https://github.com/firecracker-microvm/firecracker) · [e2b-dev/e2b](https://github.com/e2b-dev/e2b) · [opensandbox-group/OpenSandbox](https://github.com/opensandbox-group/OpenSandbox) · [google/gvisor](https://github.com/google/gvisor) | ★ 必看 | MicroVM 硬件隔离、Sentry 用户态内核、~65–125ms 冷启动、VM 内存快照恢复、暖池调度与凭据代理 | [`linux-process-mem`](./00-foundations/linux-process-mem/index.md) / [`container-primitives`](./00-foundations/container-primitives/index.md) / [`container-sandbox`](./02-agent-infra-advanced/container-sandbox/index.md) / [`microvm-warmpool`](./02-agent-infra-advanced/microvm-warmpool/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| **记忆引擎** | [letta-ai/letta](https://github.com/letta-ai/letta) & [mem0ai/mem0](https://github.com/mem0ai/mem0) | 参考 | OS 风格分层记忆抽象（Core/Recall/Archival）与事实抽取冲突消解跨会话状态管理 | [`context-compiler`](./01-agent-infra-basics/context-compiler/index.md) / [`hybrid-memory`](./01-agent-infra-basics/hybrid-memory/index.md) |
| **全链路观测** | [langfuse/langfuse](https://github.com/langfuse/langfuse) · [Arize-ai/phoenix](https://github.com/Arize-ai/phoenix) · [pydantic/logfire](https://github.com/pydantic/logfire) | ★ 必看 | OTel GenAI Span 树、Token/缓存成本统计、线上 Trace 转黄金回归数据集 | [`otel-tracing`](./02-agent-infra-advanced/otel-tracing/index.md) / [`trajectory-replay`](./02-agent-infra-advanced/trajectory-replay/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |
| **自动化评测** | [UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai) · [sierra-research/tau-bench](https://github.com/sierra-research/tau-bench) · [promptfoo/promptfoo](https://github.com/promptfoo/promptfoo) · [NVIDIA/SkillEvaluator](https://github.com/NVIDIA/SkillEvaluator) | ★ 必看 | 沙箱终态单测评测、`pass^k` 一致性指标、CI 回归门禁与红队 Prompt Injection / Tool Poisoning 扫描 | [`tool-gateway`](./01-agent-infra-basics/tool-gateway/index.md) / [`eval-harness-ci`](./02-agent-infra-advanced/eval-harness-ci/index.md) / [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) |

---

## 八、实习面试与知识复盘仓库（阶段 5）

| 仓库 | 推荐度 | 定位与已融通的冲刺专题 | 已融通节点 |
| :--- | :---: | :--- | :--- |
| [Imironman123/llm-interview-notes](https://github.com/Imironman123/llm-interview-notes) | 推荐 | 大模型算法与 Infra 高频定量速算、显存/通信与推理架构面试题查漏补缺 | [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) / [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) |
| [adongwanai/AgentGuide](https://github.com/adongwanai/AgentGuide) | 推荐 | AI Infra 核心技术与 Agent 工程架构演进（Context/MCP/沙箱/评测）系统整理 | [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) / [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) / [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) |
| [youngyangyang04/llm-master](https://github.com/youngyangyang04/llm-master) | 推荐 | Agent、MCP、vLLM/DeepSpeed 源码剖析与大厂面经深挖思路 | [`mcp-protocol`](./01-agent-infra-basics/mcp-protocol/index.md) / [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) |
| [ChanChiChoi/llm-from-zero-to-interview](https://github.com/ChanChiChoi/llm-from-zero-to-interview) | 推荐 | 从零构建 LLM（BPE/RoPE/GQA/KV Cache/LoRA）手撕题库与项目复盘叙事 | [`capstone-bench`](./05-capstone-and-internship/capstone-bench/index.md) / [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) |
