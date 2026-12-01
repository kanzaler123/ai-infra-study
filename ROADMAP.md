# AI Infra × Agent Infra 双轨全局学习路线图

> **起点画像**：已掌握 `Python / PyTorch / Transformer` 基础原理，手头有**稳定可用的单张 NVIDIA GPU**（核心 Lab 亦提供 CPU 适配路径）。  
> **双轨并行 + 跨阶段全局 DAG 原则**：
> - **宏观拓扑不再线性串行**：`阶段 0（共同基础）` 分出三条支线，**Agent Infra 轨（阶段 1 → 阶段 2）**与 **AI Infra 轨（阶段 3 → 阶段 4）完全可以并行或交替推进**，最终在 **阶段 5（跨方向融合与综合项目）** 汇合；
> - **兼容展示站同构契约**：每个节点同时维护两类前置——`prereqs`（阶段内硬前置，严格保持 3 层、每层 ≤ 4 卡、零环、零跨多层跳边，支持单向蒸馏至展示站）与 `crossPrereqs`（跨阶段真实前置，在 Study Studio 与校验脚本中组成完整的 **43 节点 / 85 边全局知识依赖网**）。
> - 所有开源书、公开课、标杆源码（[`GITHUB_RESOURCES.md`](./GITHUB_RESOURCES.md)）与 35 篇核心论文（[`papers/README.md`](./papers/README.md)）均已融通至各节点的 `§4 融通精讲`；阅读时可在 Studio 内按 **L1 概念入门 / L2 工程实战 / L3 源码研究** 分级切换。

---

## 一、宏观双轨并行与汇合拓扑

```mermaid
flowchart TD
    S0["阶段 0 · 共同基础层<br/>(7 节点 · 三支按需补课)"]

    subgraph AGENT["Agent Infra 轨道（可与 AI 轨并行推进）"]
        S1["阶段 1 · Agent Infra 基础层<br/>(7 节点 · FSM/Tool/MCP/Context/Memory)"]
        S2["阶段 2 · Agent Infra 运行时与可靠性层<br/>(7 节点 · Durable/Sandbox/OTel/Replay/Eval)"]
        S1 --> S2
    end

    subgraph AI["AI Infra 轨道（可与 Agent 轨并行推进）"]
        S3["阶段 3 · AI Infra 基础与单卡引擎层<br/>(7 节点 · GPU&CUDA模型/Roofline/KV/Paged/Triton/Batching)"]
        S4["阶段 4 · AI Infra 进阶与扩展层<br/>(8 节点 · CUDA GEMM/FlashAttn/ZeRO/3D并行/量化/nsys)"]
        S3 --> S4
    end

    S5["阶段 5 · 跨方向融合与实习准备<br/>(7 节点 · Prefix KV / XGrammar / Agentic RL / Capstone)"]

    S0 -->|"左支: asyncio → network-sse-rpc"| S1
    S0 -->|"中支: linux-process-mem → container-primitives"| S2
    S0 -->|"右支: cpp-memory → pytorch-internals → profiler"| S3
    S2 --> S5
    S4 --> S5
```

> **典型推进路线**：
> - **Agent Infra 优先线**：`S0 左/中支 → S1 → S2 → S5（Agentic Serving / Capstone）`
> - **AI Infra 优先线**：`S0 右支 → S3 → S4 → S5（Prefix KV / Constrained Decoding / Capstone）`
> - **全栈交替线**：每周 3 天推 AI Infra 轨 + 2 天推 Agent Infra 轨，两条线自然在 `agentic-prefix-kv`、`constrained-decoding`、`agentic-rl-infra` 汇合。

---

## 二、阶段内 DAG 拓扑与全量 43 节点索引（含跨阶段依赖说明）

### 阶段 0 · 共同基础（[`00-foundations/`](./00-foundations/README.md) · 7 节点 · `3 → 3 → 1`）
> **按需补课策略**：进阶段 1 前先通左支（`python-asyncio → network-sse-rpc`），进阶段 2 沙箱前通中支（`linux-process-mem → container-primitives`），进阶段 3 前通右支（`cpp-memory-cache → pytorch-internals → pytorch-profiler`）。

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 系统并发 | 1 | [`python-asyncio`](./00-foundations/python-asyncio/index.md) | Python 异步并发模型 | `[]` | 手写带 Semaphore 限并发、单任务超时重试与优雅取消的 100 并发异步调度器 |
| 1 · 系统并发 | 2 | [`linux-process-mem`](./00-foundations/linux-process-mem/index.md) | Linux 进程与虚拟内存 | `[]` | 用 strace/vmstat/nvidia-smi 定位进程信号、内存增长与 OOM 行为并写出诊断记录 |
| 1 · 系统并发 | 3 | [`cpp-memory-cache`](./00-foundations/cpp-memory-cache/index.md) | C++ 内存布局与缓存 | `[]` | 复现矩阵行/列遍历与分块 GEMM 基准实验，结合 64B Cache Line 量化解释性能差异 |
| 2 · 协议隔离 | 1 | [`network-sse-rpc`](./00-foundations/network-sse-rpc/index.md) | HTTP/SSE 与 RPC 协议 | `[python-asyncio]` | 手写支持客户端断连即取消后台任务的 SSE 流式接口与最小 JSON-RPC 2.0 帧解析器 |
| 2 · 协议隔离 | 2 | [`container-primitives`](./00-foundations/container-primitives/index.md) | 容器隔离与资源限额 | `[linux-process-mem]` | 用 unshare/Docker 复现 PID/Net 隔离与 cgroups 内存/PIDs 限额触发并记录退出码 |
| 2 · 协议隔离 | 3 | [`pytorch-internals`](./00-foundations/pytorch-internals/index.md) | PyTorch 底层与异步执行 | `[cpp-memory-cache]` | 实测同步/异步 CUDA 计时偏差，并用脚本验证 Stride 零拷贝视图与 Caching Allocator 行为 |
| 3 · 剖析编译 | 1 | [`pytorch-profiler`](./00-foundations/pytorch-profiler/index.md) | Profiler 与编译基础 | `[pytorch-internals]` | 用 torch.profiler 抓取小模型 Trace，在 Perfetto 标出 Launch 空泡并对比 torch.compile 收益 |

---

### 阶段 1 · Agent Infra 入门（[`01-agent-infra-basics/`](./01-agent-infra-basics/README.md) · 7 节点 · `2 → 3 → 2`）
> **阶段核心参考仓库**：`shareAI-lab/learn-claude-code`、`modelcontextprotocol/python-sdk`、Anthropic *Building Effective Agents* / *Effective Context Engineering*

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 核心闭环 | 1 | [`agent-loop-fsm`](./01-agent-infra-basics/agent-loop-fsm/index.md) | Agent 循环与状态机 | `[]` | 不依赖框架手写显式状态机 ReAct 循环，支持步数/超时/死循环熔断与流式事件回调 |
| 1 · 核心闭环 | 2 | [`structured-tool-call`](./01-agent-infra-basics/structured-tool-call/index.md) | 工具调用与结构化输出 | `[agent-loop-fsm]` | 用原始 HTTP+SSE 跑通并行 Tool Calling 与 Pydantic 校验失败反馈自动重试 |
| 2 · 协议上下文 | 1 | [`context-compiler`](./01-agent-infra-basics/context-compiler/index.md) | 上下文编译与预算治理 | `[agent-loop-fsm]` | 实现可控 Token 预算的 ContextCompiler，支持大输出外置句柄、摘要压缩并保前缀稳定 |
| 2 · 协议上下文 | 2 | [`mcp-protocol`](./01-agent-infra-basics/mcp-protocol/index.md) | MCP 协议与传输底层 | `[structured-tool-call]` | 基于 stdio JSON-RPC 2.0 手写最小 MCP Client/Server 并跑通能力协商与工具调用 |
| 2 · 协议上下文 | 3 | [`tool-gateway`](./01-agent-infra-basics/tool-gateway/index.md) | 工具网关与权限熔断 | `[structured-tool-call]` | 实现独立 Tool Gateway，具备风险分级、高危审批钩子、令牌桶限流与失败熔断器 |
| 3 · 记忆整合 | 1 | [`hybrid-memory`](./01-agent-infra-basics/hybrid-memory/index.md) | 混合检索与跨会话记忆 | `[context-compiler]` | 用 SQLite FTS5 + 本地向量 + RRF 搭建混合记忆库，在 30 题自建集量化对比 Recall@5 |
| 3 · 记忆整合 | 2 | [`minimal-harness`](./01-agent-infra-basics/minimal-harness/index.md) | 最小 Harness 整合 | `[hybrid-memory, mcp-protocol, tool-gateway]` | 整合状态机、MCP 网关、Context 编译器与记忆库，跑通完整多轮任务端到端冒烟测试 |

---

### 阶段 2 · Agent Infra 进阶（[`02-agent-infra-advanced/`](./02-agent-infra-advanced/README.md) · 7 节点 · `2 → 3 → 2`）
> **阶段核心参考仓库**：`temporalio/sdk-python`、`langchain-ai/langgraph`、`firecracker-microvm/firecracker`、`e2b-dev/e2b`、`opensandbox-group/OpenSandbox`、`langfuse/langfuse`、`Arize-ai/phoenix`、`UKGovernmentBEIS/inspect_ai`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 可靠编排 | 1 | [`durable-execution`](./02-agent-infra-advanced/durable-execution/index.md) | 持久化执行与断点续跑 | `[]` | 用 SQLite WAL/Checkpoint 实现崩溃续跑与挂起审批，强杀进程重启后零重复调用已完成步骤 |
| 1 · 可靠编排 | 2 | [`multi-agent-orch`](./02-agent-infra-advanced/multi-agent-orch/index.md) | 多 Agent 异步编排 | `[durable-execution]` | 实现 Supervisor-Worker 扇出扇入并发编排，带全局配额背压、独立上下文与单分支容错 |
| 2 · 隔离观测 | 1 | [`otel-tracing`](./02-agent-infra-advanced/otel-tracing/index.md) | OTel 全链路追踪体系 | `[durable-execution, multi-agent-orch]` | 接入兼容 OTel GenAI 语义的 Span 采集，输出含耗时瀑布图与 Token/缓存成本拆解的报告 |
| 2 · 隔离观测 | 2 | [`container-sandbox`](./02-agent-infra-advanced/container-sandbox/index.md) | 容器加固与代码沙箱 | `[]` | 搭建加固 Docker 沙箱服务并通过红队自测（拦住 Fork Bomb、内存炸弹、死循环与断网逃逸） |
| 2 · 隔离观测 | 3 | [`microvm-warmpool`](./02-agent-infra-advanced/microvm-warmpool/index.md) | MicroVM 沙箱与暖池 | `[container-sandbox]` | 完成 Docker/gVisor/Firecracker 隔离架构分析，并实现容器预热暖池对比优化前后 P95 冷启动 |
| 3 · 回放评测 | 1 | [`trajectory-replay`](./02-agent-infra-advanced/trajectory-replay/index.md) | 确定性轨迹回放调试 | `[otel-tracing]` | 实现工具录制与离线 Mock 回放引擎，能零副作用复现历史轨迹并完成失败根因分类统计 |
| 3 · 回放评测 | 2 | [`eval-harness-ci`](./02-agent-infra-advanced/eval-harness-ci/index.md) | 自动化评测与回归门禁 | `[trajectory-replay, microvm-warmpool]` | 搭出 20~30 题自动化 Eval Harness，输出 pass@1 / pass^3 / 延迟成本对比表与退化阻断阈值 |

---

### 阶段 3 · AI Infra 入门（[`03-ai-infra-basics/`](./03-ai-infra-basics/README.md) · 7 节点 · `2 → 3 → 2`）
> **阶段核心参考仓库**：`stanford-cs336/lectures`、`srush/triton-puzzles`、`gpu-mode/lectures`、`GeeeekExplorer/nano-vllm`、`sgl-project/mini-sglang`、`bojieli/ai-infra-book`、`romitjain/awesome-llm-systems`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 硬件建模 | 1 | [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) | GPU 架构与存储层次 | `[]` | 摸清本机 GPU 的 SM/Warp/Tensor Core/HBM 规格，用微基准实测显存带宽与算力上限 |
| 1 · 硬件建模 | 2 | [`roofline-arithmetic`](./03-ai-infra-basics/roofline-arithmetic/index.md) | Roofline 与推理算术 | `[gpu-architecture]` | 画出本机 GPU Roofline 曲线，定位 VectorAdd/LayerNorm/GEMM/MatVec 瓶颈并算清拐点 |
| 2 · 算子缓存 | 1 | [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) | 推理两阶段与 KV 账本 | `[roofline-arithmetic]` | 单卡实测有无 KV Cache 的逐 Token 延迟与显存曲线，在固定模型与 memory_allocated 净增量口径下完成公式对账与误差归因 |
| 2 · 算子缓存 | 2 | [`paged-attention`](./03-ai-infra-basics/paged-attention/index.md) | PagedAttention 显存分页 | `[kv-cache-phases]` | 手写带 BlockTable 与空闲块池的迷你分页 KV 管理器，验证碎片消除与 Copy-on-Write |
| 2 · 算子缓存 | 3 | [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) | Triton 算子融合入门 | `[roofline-arithmetic]` | 通关 Triton Puzzles 核心题并单卡手写 Fused Softmax + RMSNorm，实测带宽超越 PyTorch 朴素版 |
| 3 · 调度引擎 | 1 | [`continuous-batching`](./03-ai-infra-basics/continuous-batching/index.md) | 连续批处理与引擎调度 | `[paged-attention]` | 精读 nano-vllm/mini-sglang 调度核心并手写支持动态入队、完成释放与抢占的迭代级调度器 |
| 3 · 调度引擎 | 2 | [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) | 单卡推理引擎部署压测 | `[continuous-batching, triton-kernels]` | 在单卡部署 vLLM/SGLang 跑通多并发压测，绘制并发-TTFT-TPOT-吞吐曲线并分析 CUDA Graph 收益 |

---

### 阶段 4 · AI Infra 进阶（[`04-ai-infra-advanced/`](./04-ai-infra-advanced/README.md) · 8 节点 · `3 → 3 → 2`）
> **阶段核心参考仓库**：`jax-ml/scaling-book`、Hugging Face *Ultra-Scale Playbook*、MIT 6.5940、CMU 10-414、`LeetGPU`、`NVIDIA/Megatron-LM`、`microsoft/DeepSpeed`、`vllm-project/vllm`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 算子显存 | 1 | [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) | CUDA 归约与 GEMM | `[]` | 在单卡/LeetGPU 完成 CUDA 并行归约与 Shared Memory Tiled GEMM，消除 Bank Conflict 并测 GFLOPS |
| 1 · 算子显存 | 2 | [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) | 训练显存账本与 ZeRO | `[]` | 单卡实测 FP32/BF16+AdamW/重计算显存峰值并精确对账，推导出 ZeRO-1/2/3 显存与通信公式 |
| 1 · 算子显存 | 3 | [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) | 分块预填充与 PD 分离 | `[]` | 拆解 Sarathi-Serve/DistServe 原理，在单卡实测长 Prompt 混合负载下 Chunked Prefill 对 TPOT 的改善 |
| 2 · 核心算法 | 1 | [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) | FlashAttention 实现 | `[cuda-gemm-opt]` | 推导 Online Softmax 并用 Triton 实现简化版 FlashAttention Forward，实测长序列显存与速度优势 |
| 2 · 核心算法 | 2 | [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) | 集合通信与 3D 并行 | `[train-memory-zero]` | 单机多进程手写 Ring-AllReduce 与 Megatron TP 线性层并对齐梯度，写齐 DP/TP/PP 通信计算器 |
| 2 · 核心算法 | 3 | [`quant-spec-decode`](./04-ai-infra-advanced/quant-spec-decode/index.md) | 模型量化与投机解码 | `[chunked-pd-serving]` | 单卡实测 W4A16(AWQ)/FP8 量化在不同 batch 下的收益拐点，并手写拒绝采样验证投机解码无损性 |
| 3 · 扩展剖析 | 1 | [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) | MoE 专家并行与长上下文 | `[flash-attention, nccl-3d-parallel]` | 拆解 Ring Attention/Ulysses CP 与 DeepSeek-V3 MoE EP/DualPipe 通信掩盖，完成量化成本分析笔记 |
| 3 · 扩展剖析 | 2 | [`nsys-ncu-cluster`](./04-ai-infra-advanced/nsys-ncu-cluster/index.md) | nsys/ncu 剖析与互联 | `[flash-attention, nccl-3d-parallel, quant-spec-decode]` | 单卡注入 4 类典型性能反模式并用 nsys/ncu 逐一抓取定位与修复，输出完整优化前后对照表 |

---

### 阶段 5 · 融合项目 / 实习准备（[`05-capstone-and-internship/`](./05-capstone-and-internship/README.md) · 7 节点 · `3 → 2 → 2`）
> **阶段核心参考仓库**：`sgl-project/sglang`、`LMCache/LMCache`、`kvcache-ai/Mooncake`、`mlc-ai/xgrammar`、`volcengine/verl`、`OpenRLHF/OpenRLHF`、`Imironman123/llm-interview-notes`、`adongwanai/AgentGuide`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 交叉专题 | 1 | [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) | Agent 前缀与 KV 协同 | `[]` | 单卡跑 SGLang/vLLM 压测多轮 Agent 负载，量化 Radix/Prefix Cache 命中与工具等待期 KV 成本 |
| 1 · 交叉专题 | 2 | [`constrained-decoding`](./05-capstone-and-internship/constrained-decoding/index.md) | 语法受限解码引擎 | `[]` | 拆解 XGrammar 掩码重叠原理，手写极简 JSON Schema FSM LogitsProcessor 并实测吞吐开销 |
| 1 · 交叉专题 | 3 | [`agentic-rl-infra`](./05-capstone-and-internship/agentic-rl-infra/index.md) | Agentic RL 基础设施 | `[]` | 精读 verl (HybridFlow) 架构与 3D-HybridEngine 权重重切分，单卡跑通极简多步 Rollout-更新闭环 |
| 2 · 融合实战 | 1 | [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) | 端到端融合项目落地 | `[agentic-prefix-kv, constrained-decoding]` | 选定 1 个 AI Infra × Agent Infra 融合项目完成架构设计、核心代码与自动化测试，可一键复现 |
| 2 · 融合实战 | 2 | [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) | 定量速算与系统设计 | `[agentic-prefix-kv, agentic-rl-infra]` | 沉淀 6 道高频系统设计（高并发推理网关/Agent 沙箱平台/多轮 KV 池化等）完整白板方案与速算卡 |
| 3 · 验收冲刺 | 1 | [`capstone-bench`](./05-capstone-and-internship/capstone-bench/index.md) | 压测复盘与展示站蒸馏 | `[capstone-build]` | 产出融合项目端到端压测报告、Bottleneck Trace 复盘，并蒸馏同步至 kanzaler123.github.io 展示站 |
| 3 · 验收冲刺 | 2 | [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) | 手撕代码与实习模拟 | `[capstone-bench, infra-sys-design]` | 完成高频手撕题清单（算子/并发/状态机）、简历量化重写与至少 2 轮完整项目深挖模拟面试 |
