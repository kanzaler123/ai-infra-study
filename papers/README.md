# 核心与前沿论文精读 & 实验复现库（已融通进六阶段学习体系）

> **融通说明**：本库精选的 **35 篇 AI Infra × Agent Infra 顶会论文与权威工程文**（2025–2026 前沿 + 经典奠基）已**全部拆解融通进对应学习节点的 `§4 融通精讲`** 中，并打通了节点内原生「已读勾选」同步。  
> **用法**：
> 1. 日常学到任意节点时，可直接在**节点学习台顶部面板**查看并勾选关联论文，进度自动与本表实时双向同步；
> 2. 点击下表「对应节点」链接即可一键跳入该节点精讲与单卡/本地复现 Lab；写深度推导可点右上角 **`+ 新建论文精读`**。

---

## 一、2025–2026 前沿重磅论文（最新方向 · 强复现价值）

| 优先级 | 会议 / 年份 | 论文标题与官方仓库 | 对应节点 | 单卡 / 本地实验复现切入点 | 已读 |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **P0** | PVLDB 2026 / arXiv '25 | **Continuum**: *Efficient and Robust Multi-Turn LLM Agent Scheduling with KV Cache Time-to-Live* · [Hanchenli/vllm-continuum](https://github.com/Hanchenli/vllm-continuum) | [`agentic-prefix-kv`](../05-capstone-and-internship/agentic-prefix-kv/index.md) | 单卡模拟多轮工具调用停顿（1~8s），对比「立即驱逐 KV」vs「KV TTL 保活窗口」下的端到端 Job Completion Time 与重算比例 | `[ ]` |
| **P0** | FAST 2025 | **Mooncake**: *A KVCache-centric Disaggregated Architecture for LLM Serving* · [kvcache-ai/Mooncake](https://github.com/kvcache-ai/Mooncake) | [`agentic-prefix-kv`](../05-capstone-and-internship/agentic-prefix-kv/index.md) / [`chunked-pd-serving`](../04-ai-infra-advanced/chunked-pd-serving/index.md) | 复现单机分层 KV 卸载模型（GPU → Host DRAM → Disk），测量不同前缀长度下“从 DRAM 恢复 vs 重跑 Prefill”的耗时拐点 | `[ ]` |
| **P0** | EuroSys 2025 (Best Paper) | **CacheBlend**: *Fast LLM Serving for RAG with Cached Knowledge Fusion* · [YaoJiayi/CacheBlend](https://github.com/YaoJiayi/CacheBlend) | [`agentic-prefix-kv`](../05-capstone-and-internship/agentic-prefix-kv/index.md) / [`hybrid-memory`](../01-agent-infra-basics/hybrid-memory/index.md) | 单卡小模型实验：拼装非前缀检索 Chunk 的预计算 KV，仅重算 Top-15% 偏差 Token，对比全量 Prefill 的 TTFT 与困惑度/准确率 | `[ ]` |
| **P0** | MLSys 2025 | **FlashInfer**: *Efficient and Customizable Attention Engine for LLM Inference Serving* · [flashinfer-ai/flashinfer](https://github.com/flashinfer-ai/flashinfer) | [`paged-attention`](../03-ai-infra-basics/paged-attention/index.md) / [`flash-attention`](../04-ai-infra-advanced/flash-attention/index.md) | 用 `flashinfer` 对比 PyTorch SDPA 在变长多请求 Batch + Paged KV + 共享前缀（Cascade Attention）上的单卡 Kernel 延迟 | `[ ]` |
| **P0** | EuroSys 2025 | **HybridFlow (verl)**: *A Flexible and Efficient RLHF Framework* · [volcengine/verl](https://github.com/volcengine/verl) | [`agentic-rl-infra`](../05-capstone-and-internship/agentic-rl-infra/index.md) | 精读 3D-HybridEngine 权重重切分逻辑，单卡跑 0.5B/1.5B 模型极简 GRPO 多步工具 Rollout + Observation Loss Mask 闭环 | `[ ]` |
| **P0** | NeurIPS 2025 | **AReaL**: *A Large-Scale Asynchronous Reinforcement Learning System for Language Reasoning* · [inclusionAI/AReaL](https://github.com/inclusionAI/AReaL) | [`agentic-rl-infra`](../05-capstone-and-internship/agentic-rl-infra/index.md) | 模拟长尾生成耗时分布（90% 短轨迹 + 10% 极长轨迹），对比同步 RL 等待气泡 vs 异步可中断 Rollout + Staleness 裁剪的吞吐收益 | `[ ]` |
| **P0** | arXiv 2025.02 | **NSA (Native Sparse Attention)**: *Hardware-Aligned and Natively Trainable Sparse Attention* (`arXiv:2502.11089`) | [`moe-cp-scaling`](../04-ai-infra-advanced/moe-cp-scaling/index.md) / [`flash-attention`](../04-ai-infra-advanced/flash-attention/index.md) | 用 Triton 实现简化版「块压缩 + 块选择 + 滑窗」三分支硬件对齐稀疏注意力 Forward，单卡测 16K~32K 序列加速比 | `[ ]` |
| **P0** | arXiv 2025.01 | **DeepSeek-V3 & Open Source Week**: *MLA / FP8 / DualPipe / DeepEP / DeepGEMM / FlashMLA* · [deepseek-ai/open-infra-index](https://github.com/deepseek-ai/open-infra-index) | [`moe-cp-scaling`](../04-ai-infra-advanced/moe-cp-scaling/index.md) / [`cuda-gemm-opt`](../04-ai-infra-advanced/cuda-gemm-opt/index.md) | 精读 `DeepGEMM`（仅 ~300 行核心 FP8 JIT GEMM）与 `DualPipe` 双向调度图，写模拟器复现 DualPipe 零气泡调度时间线 | `[ ]` |
| **P0** | arXiv 2025.01 | **DeepSeek-R1**: *Incentivizing Reasoning Capability in LLMs via Reinforcement Learning* (`arXiv:2501.12948`) · [deepseek-ai/DeepSeek-R1](https://github.com/deepseek-ai/DeepSeek-R1) | [`agentic-rl-infra`](../05-capstone-and-internship/agentic-rl-infra/index.md) | 单卡用 1.5B 底座模型在可验证数学/代码小题上跑最小 GRPO 实验，观察长度增长与格式/正确率奖励曲线 | `[ ]` |
| **P0** | NeurIPS 2025 | **EAGLE-3**: *Scaling up Inference Acceleration of LLMs via Training-Time Test* · [SafeAILab/EAGLE](https://github.com/SafeAILab/EAGLE) | [`quant-spec-decode`](../04-ai-infra-advanced/quant-spec-decode/index.md) | 单卡对比 Vanilla Decode vs EAGLE-3 多层特征融合草稿头在代码/对话/推理三类任务上的平均接受长度 $\tau$ 与加速比 | `[ ]` |
| **P0** | arXiv 2025 | **LMCache**: *An Efficient KV Cache Layer for Enterprise-Scale LLM Inference* · [LMCache/LMCache](https://github.com/LMCache/LMCache) | [`agentic-prefix-kv`](../05-capstone-and-internship/agentic-prefix-kv/index.md) | 单卡把 `LMCache` 挂载到 vLLM，实测长文档多轮问答下 CPU RAM 卸载与跨请求复用的 TTFT 降低幅度 | `[ ]` |
| **P0** | NeurIPS 2024 (Spotlight) | **FlashAttention-3**: *Fast and Accurate Attention with Asynchrony and Low-precision* (`arXiv:2407.08608`) · [Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention) | [`flash-attention`](../04-ai-infra-advanced/flash-attention/index.md) | 对比 FA-2 与 FA-3 Producer-Consumer 异步流水线思想；在单卡复现块级 FP8 量化引入离群值误差 vs Hadamard 不相干变换降误差 | `[ ]` |
| **P1** | ICLR 2025 | **OpenHands**: *An Open Platform for AI Software Developers as Generalist Agents* (`arXiv:2407.16741`) · [OpenHands/OpenHands](https://github.com/OpenHands/OpenHands) | [`minimal-harness`](../01-agent-infra-basics/minimal-harness/index.md) / [`container-sandbox`](../02-agent-infra-advanced/container-sandbox/index.md) | 对比 OpenHands 完整事件流运行时与 `SWE-agent/mini-swe-agent`（~100 行纯 bash 循环）在本地沙箱任务上的复杂度与成功率权衡 | `[ ]` |
| **P1** | ICLR 2025 | **ThunderKittens**: *Simple, Fast, and Adorable AI Kernels* · [HazyResearch/thunderkittens](https://github.com/HazyResearch/thunderkittens) | [`cuda-gemm-opt`](../04-ai-infra-advanced/cuda-gemm-opt/index.md) | 研读 Tile-centric 编程抽象如何用极少代码逼近 CUTLASS 性能，对比 Triton 与 CUDA 编程范式差异 | `[ ]` |

---

## 二、AI Infra 不可绕过的经典奠基论文（阶段 3~4）

| 优先级 | 会议 / 年份 | 论文标题与官方仓库 | 对应节点 | 单卡 / 本地实验复现切入点 | 已读 |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **P0** | SOSP 2023 | **vLLM / PagedAttention**: *Efficient Memory Management for LLM Serving with PagedAttention* · [vllm-project/vllm](https://github.com/vllm-project/vllm) | [`paged-attention`](../03-ai-infra-basics/paged-attention/index.md) | 对照 `GeeeekExplorer/nano-vllm` 手写 BlockTable + CoW，在模拟变长请求流上复现 60%+ 显存碎片消除实验 | `[ ]` |
| **P0** | OSDI 2022 | **Orca**: *A Distributed Serving System for Transformer-Based Generative Models* | [`continuous-batching`](../03-ai-infra-basics/continuous-batching/index.md) | 单卡手写 Static Batching vs Iteration-level Continuous Batching 模拟器，复现不同长度方差下的吞吐与排队延迟对比 | `[ ]` |
| **P0** | NeurIPS 2024 | **SGLang**: *Efficient Execution of Structured Language Model Programs* · [sgl-project/sglang](https://github.com/sgl-project/sglang) | [`agentic-prefix-kv`](../05-capstone-and-internship/agentic-prefix-kv/index.md) / [`vllm-sglang-lab`](../03-ai-infra-basics/vllm-sglang-lab/index.md) | 对照 `sgl-project/mini-sglang` 复现 Radix Tree 前缀缓存 + LRU 驱逐 + Jump-Forward 结构化加速单卡压测 | `[ ]` |
| **P0** | OSDI 2024 | **Sarathi-Serve**: *Taming Throughput-Latency Tradeoff in LLM Inference* | [`chunked-pd-serving`](../04-ai-infra-advanced/chunked-pd-serving/index.md) | 单卡混合负载（8 条短 Decode + 周期注入 16K 长 Prompt）复现开启 Chunked Prefill 前后的 P99 TPOT 毛刺对比 | `[ ]` |
| **P0** | OSDI 2024 | **DistServe**: *Disaggregating Prefill and Decoding for Goodput-optimized LLM Serving* | [`chunked-pd-serving`](../04-ai-infra-advanced/chunked-pd-serving/index.md) | 写一个 Goodput 仿真脚本，对比共卡（Colocated）与 PD 分离在不同 TTFT/TPOT SLO 组合下的最大有效 QPS | `[ ]` |
| **P0** | OSDI 2024 | **Parrot**: *Efficient Serving of LLM-based Applications with Semantic Variables* · [microsoft/ParrotServe](https://github.com/microsoft/ParrotServe) | [`agentic-prefix-kv`](../05-capstone-and-internship/agentic-prefix-kv/index.md) / [`multi-agent-orch`](../02-agent-infra-advanced/multi-agent-orch/index.md) | 复现多步 Agent DAG 感知调度思路：识别共享前缀子任务并做聚合路由，对比朴素先来先服务延迟 | `[ ]` |
| **P0** | 2024 | **XGrammar**: *Flexible and Efficient Structured Generation Engine for LLMs* · [mlc-ai/xgrammar](https://github.com/mlc-ai/xgrammar) | [`constrained-decoding`](../05-capstone-and-internship/constrained-decoding/index.md) | 手写词表预处理 + 上下文无关掩码缓存 Demo，并在单卡 vLLM/SGLang 实测开启 XGrammar JSON 约束的吞吐开销 | `[ ]` |
| **P0** | NeurIPS 2022 / ICLR 2024 | **FlashAttention-1 & 2**: *Fast and Memory-Efficient Exact Attention with IO-Awareness* · [Dao-AILab/flash-attention](https://github.com/Dao-AILab/flash-attention) | [`flash-attention`](../04-ai-infra-advanced/flash-attention/index.md) | 用 Triton 从零写出 Online Softmax + Causal FlashAttention-2 Forward，复现 1K→8K 序列显存线性增长与加速比曲线 | `[ ]` |
| **P0** | SC 2020 | **ZeRO**: *Memory Optimizations Toward Training Trillion Parameter Models* · [microsoft/DeepSpeed](https://github.com/microsoft/DeepSpeed) | [`train-memory-zero`](../04-ai-infra-advanced/train-memory-zero/index.md) | 单卡跑 120M~300M GPT 精确核对 $16\Psi$ 静态显存 + 激活重计算，并手写 ZeRO-1/2/3 分片通信量仿真对比 | `[ ]` |
| **P0** | SC 2021 / MLSys 2023 | **Megatron-LM**（TP / 1F1B PP / Sequence Parallelism & Selective Recomputation）· [NVIDIA/Megatron-LM](https://github.com/NVIDIA/Megatron-LM) | [`nccl-3d-parallel`](../04-ai-infra-advanced/nccl-3d-parallel/index.md) | 单机多进程（`gloo`）手写 ColumnParallel + RowParallel Linear 与单卡完全对齐梯度；画 1F1B vs GPipe 激活显存对比 | `[ ]` |
| **P0** | MLSys 2024 | **AWQ**: *Activation-aware Weight Quantization for LLM Compression and Acceleration* · [mit-han-lab/llm-awq](https://github.com/mit-han-lab/llm-awq) | [`quant-spec-decode`](../04-ai-infra-advanced/quant-spec-decode/index.md) | 单卡实测同一模型 BF16 vs W4A16 (AWQ) 在 `batch=1 / 4 / 16 / 64` 下的 Decode 速度曲线，亲手找出反量化收益拐点 | `[ ]` |
| **P1** | ICML 2023 | **SmoothQuant**: *Accurate and Efficient Post-Training Quantization for LLMs* · [mit-han-lab/smoothquant](https://github.com/mit-han-lab/smoothquant) | [`quant-spec-decode`](../04-ai-infra-advanced/quant-spec-decode/index.md) | 在单卡小模型上统计各层线性投影的激活通道最大值分布，复现平滑因子 $s_j$ 将激活离群值迁移到权重的误差对比 | `[ ]` |
| **P0** | ICML 2023 | **Speculative Decoding**: *Fast Inference from Transformers via Speculative Decoding* | [`quant-spec-decode`](../04-ai-infra-advanced/quant-spec-decode/index.md) | 单卡用 0.5B Draft + 3B Target 亲手实现修改版拒绝采样，实测不同接受率 $\alpha$ 和步长 $\gamma$ 下的真实加速比 | `[ ]` |
| **P1** | ICLR 2024 | **Ring Attention**: *Blockwise Transformers for Near-Infinite Context* | [`moe-cp-scaling`](../04-ai-infra-advanced/moe-cp-scaling/index.md) | 单机 4 进程模拟 Causal Ring Attention，复现「顺序切分严重负载不均」vs「ZigZag 切分均衡负载」的计算步数对比 | `[ ]` |
| **P1** | CACM 2009 | **Roofline**: *An Insightful Visual Performance Model for Multicore Architectures* | [`roofline-arithmetic`](../03-ai-infra-basics/roofline-arithmetic/index.md) | 实测本机 NVIDIA GPU 显存带宽和 FP16 Tensor Core 算力，把 6 种基础算子打点到自绘 Roofline 图上 | `[ ]` |

---

## 三、Agent Infra 经典论文与权威工程实践（阶段 1~2）

| 优先级 | 会议 / 年份 | 论文 / 工程文与开源参考 | 对应节点 | 本地实验复现切入点 | 已读 |
| :---: | :---: | :--- | :--- | :--- | :---: |
| **P0** | NSDI 2020 | **Firecracker**: *Lightweight Virtualization for Serverless Applications* · [firecracker-microvm/firecracker](https://github.com/firecracker-microvm/firecracker) | [`microvm-warmpool`](../02-agent-infra-advanced/microvm-warmpool/index.md) | 对比裸进程 / 加固 Docker / 暖池容器的冷启动 P95 与资源隔离测试（Fork Bomb / OOM / 断网） | `[ ]` |
| **P0** | ICLR 2024 | **SWE-bench** & **SWE-agent / mini-swe-agent** · [SWE-agent/mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | [`eval-harness-ci`](../02-agent-infra-advanced/eval-harness-ci/index.md) / [`minimal-harness`](../01-agent-infra-basics/minimal-harness/index.md) | 精读 `mini-swe-agent` 核心 ~100 行代码，用你的安全沙箱搭建 20 题本地 Python Bug 修复终态单测 Eval Harness | `[ ]` |
| **P0** | 2024 / 2025 | **τ-bench / τ²-bench**: *A Benchmark for Tool-Agent-User Interaction* · [sierra-research/tau-bench](https://github.com/sierra-research/tau-bench) | [`eval-harness-ci`](../02-agent-infra-advanced/eval-harness-ci/index.md) | 在本地评测集上为每题跑 $k=3$ 次，复现并分析 `pass@3` 与 `pass^3` 的巨大落差及失败根因分类 | `[ ]` |
| **P0** | 2024–2025 (Anthropic) | *Building Effective Agents* / *Effective Context Engineering* / *Multi-Agent Research System* / *Demystifying Evals* | [`agent-loop-fsm`](../01-agent-infra-basics/agent-loop-fsm/index.md) / [`context-compiler`](../01-agent-infra-basics/context-compiler/index.md) / [`multi-agent-orch`](../02-agent-infra-advanced/multi-agent-orch/index.md) / [`eval-harness-ci`](../02-agent-infra-advanced/eval-harness-ci/index.md) | 逐条落进你的 `mini_harness`：显式状态机、大输出外置句柄、Supervisor-Worker 扇出背压与误差分析 | `[ ]` |
| **P1** | 2023 | **MemGPT**: *Towards LLMs as Operating Systems* · [letta-ai/letta](https://github.com/letta-ai/letta) | [`hybrid-memory`](../01-agent-infra-basics/hybrid-memory/index.md) | 用 SQLite FTS5 + 向量 RRF 复现工作内存与外部持久化记忆的换入换出，量化对比 Recall@5 | `[ ]` |
| **P1** | ICLR 2023 | **ReAct**: *Synergizing Reasoning and Acting in Language Models* | [`agent-loop-fsm`](../01-agent-infra-basics/agent-loop-fsm/index.md) | 对比无工具纯 CoT vs ReAct 循环在多步工具查询任务上的幻觉率与步数开销 | `[ ]` |

---

## 四、推荐论文复现最小闭环（避免光看不动手）

1. **先读三遍重点**：第 1 遍只看 Abstract + Intro + 架构图（搞清瓶颈）；第 2 遍精推导核心公式与系统调度图；第 3 遍翻官方 GitHub 对应核心文件。
2. **用单卡复现「核心主张」而非复现整篇论文全部大集群表格**：例如读 *Mooncake* / *Continuum* 不需要 100 张 H100——在单张显卡上构造多轮工具等待负载，照样能精准复现“KV 驱逐重算 vs 保留/卸载”的延迟曲线！
3. **沉淀进本库**：学到对应节点时可直接在节点顶部勾选已读，点 **`+ 新建论文精读`** 写清推导与质疑，实验脚本丢进对应节点的 `labs/`，复现出的好结果最终都可以蒸馏同步到 `kanzaler123.github.io`。
