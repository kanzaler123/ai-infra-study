# AI Infra × Agent Infra 双轨全局学习路线图（0→100 · 8 阶段 66 节点）

> **全人群 0→100 入口**：本路线图不预设你已经掌握 Python、PyTorch 或 Transformer！**纯零基础学习者**可从 **阶段 0A（0→20）→ 阶段 0B（20→40）** 一路手写微梯度、BPE 与 Mini-LLM 起跑，全部 66 个节点的内置核心实验均为 **Tier 0 纯 CPU 零下载可跑**（在线静态版 [Study Studio 4.0](https://kanzaler123.github.io/ai-infra-study/) 还支持浏览器 **Pyodide WASM 免安装直接跑测**）；**有工程或算法基础的同学**可先用顶栏 **「🧭 3 分钟起跑线诊断（Placement Diagnostic）」** 精准定位起跑点、直接跳级进入目标轨道！  
> **双轨并行 + 跨阶段全局 DAG 原则**：
> - **起跑梯 → 双轨并行 → 融合交付**：`0A（工程启蒙）→ 0B（手写 LLM）→ 0C（系统底层与 torch.compile）` 之后，**Agent Infra 轨（阶段 1 → 阶段 2）**与 **AI Infra 轨（阶段 3 → 阶段 4）完全可以并行或交替推进**，最终在 **阶段 5（跨方向融合、生产飞轮与实习冲刺）** 汇合，并分别沉淀为 [`projects/mini-llm-stack/`](./projects/mini-llm-stack/README.md)（36 模块）与 [`projects/mini-agent-os/`](./projects/mini-agent-os/README.md)（36 模块）两大渐进式集成工程；
> - **严格 DAG 同构契约**：每个节点同时维护两类前置——`prereqs`（阶段内硬前置，严格保持 3 层、每层 ≤ 4 卡、零环、零跨多层跳边）与 `crossPrereqs`（跨阶段真实前置），组成 **8 阶段 · 66 节点 · 127 条依赖边（65 内边 + 62 跨边）的全局无环知识网**；
> - **Study Studio 4.0 认知倍增引擎**：全部 66 个节点均已升级为 **7 大支柱 DDIA 专著级章节**（`§0` 零基础直觉与常见误区 + 数学推演 + 架构决策树 + 生产战例 + 行级源码解剖 + Staff 级面试题），配套 **66/66 Red→Green TDD Kata & 故障注入演练**、**26 套零依赖交互式模拟器（覆盖 41 个核心节点）**、**18 类参数化定量速算闯关**、**FSRS-4.5 间隔复习 + Anki 导出**、**闭卷费曼与 AI 苏格拉底考官**、**225+ 全栈术语悬浮词典**、**46+ 顶级开源项目源码四件套吸收卡**与 **55 篇核心与 2025–2026 前沿论文精读映射**。

---

## 零、3 分钟起跑线诊断（有基础同学快速跳级通道）

打开 [Study Studio 4.0](https://kanzaler123.github.io/ai-infra-study/)（或本地运行 `npm run studio`）后点击顶栏 **「🧭 3 分钟测我的起跑线」**，系统会根据你的背景自动推荐跳级路线；你也可直接对照下表自助定级：

| 当前背景画像 | 建议起跑阶段 | 快速校验 / 跳级方式 | 推荐推进路线 |
| :--- | :---: | :--- | :--- |
| **纯零基础 / 非科班转行 / 刚学完基础语法** | **阶段 0A** (`00a-zero-foundations`) | 按顺序从 `shell-git-uv` 敲起，用 L0 卡片 + 225+ 悬浮词典消除术语墙 | `0A → 0B → 0C → 1/3 → 2/4 → 5` |
| **会写 Python 工程，但没手写过 Autograd / BPE / Transformer** | **阶段 0B** (`00b-llm-from-scratch`) | 速过 `0A` 的 `computer-bits-mem` / `cpu-gpu-mental` 测试后直接开 0B | `0B → 0C → 1/3 → 2/4 → 5` |
| **已掌握 PyTorch & Transformer，缺高并发/Linux/CUDA 底层系统感** | **阶段 0C** (`00-foundations`) | 按需补左支（Agent）/ 中支（沙箱）/ 右支（AI Infra） | `0C → (1→2) ∥ (3→4) → 5` |
| **做过 Agent 应用或微调，主攻大厂 AI/Agent Infra 实习或社招冲刺** | **阶段 1 或 3**（直切主轨） | 先跑 `python scripts/run-labs.py --stage 00-foundations` 查漏，再直入主轨与阶段 5 融合 | `(1→2) ∥ (3→4) → 5` |

---

## 一、宏观 8 阶段起跑、双轨并行与汇合拓扑

```mermaid
flowchart TD
    S0A["阶段 0A · 零基础编程与系统启蒙 (0→20)<br/>(6 节点 · Shell/Python/Bits/HTTP/CPU-GPU/Test)"]
    S0B["阶段 0B · 数学直觉与手写 LLM (20→40)<br/>(6 节点 · Math/Micrograd/BPE/RoPE/Transformer/Train)"]
    S0C["阶段 0C · 双轨系统底层底座 (40→55)<br/>(8 节点 · asyncio/SSE-RPC · Linux/Container · C++/PyTorch/compile)"]

    S0A --> S0B
    S0B --> S0C
    S0A -.->|"仅走 Agent 轨可并行预览"| S0C

    subgraph AGENT["Agent Infra 轨道 → projects/mini-agent-os/"]
        S1["阶段 1 · Agent Infra 入门<br/>(8 节点 · FSM/Tool/CodeAct/MCP/Context/Memory/Harness)"]
        S2["阶段 2 · Agent Infra 进阶<br/>(10 节点 · Durable/MultiAgent/A2A/Sandbox/Browser/OTel/Eval/Security)"]
        S1 --> S2
    end

    subgraph AI["AI Infra 轨道 → projects/mini-llm-stack/"]
        S3["阶段 3 · AI Infra 入门与单卡引擎<br/>(8 节点 · GPU/Roofline/KV/Paged/Triton/Batching/vLLM/GGUF)"]
        S4["阶段 4 · AI Infra 进阶与集群扩展<br/>(12 节点 · GEMM/FlashAttn/Data/CuTe-FP4/ZeRO-3D/PD/Quant/MoE/Net-K8s/EPD)"]
        S3 --> S4
    end

    S5["阶段 5 · 跨方向融合与实习冲刺 (85→100)<br/>(8 节点 · Prefix KV / XGrammar / Agentic RL / Flywheel / Capstone / Bench / Mock)"]

    S0C -->|"左/中支: asyncio / SSE / Linux / Container"| S1
    S0C -->|"右支: C++ Cache / PyTorch / Profiler / compile"| S3
    S2 --> S5
    S4 --> S5
```

> **两大渐进式集成枢纽**：
> - **[`projects/mini-llm-stack/`](./projects/mini-llm-stack/README.md)**：将 `0B + 0C + 3 + 4 + 5` 的 36 个核心 Kata 串联为一台完整 LLM 引擎，用 `python projects/mini-llm-stack/verify_stack.py` 随时盘点与端到端回归。
> - **[`projects/mini-agent-os/`](./projects/mini-agent-os/README.md)**：将 `0A + 0C + 1 + 2 + 5` 的 36 个核心 Kata 串联为一台生产级 Agent Runtime OS，用 `python projects/mini-agent-os/verify_os.py` 随时盘点与端到端回归。

---

## 二、阶段内 DAG 拓扑与全量 66 节点索引（8 阶段）

### 阶段 0A · 零基础编程与系统启蒙（[`00a-zero-foundations/`](./00a-zero-foundations/README.md) · 6 节点 · `2 → 2 → 2`）
> **起跑定位（0→20）**：零硬件门槛（纯 CPU 笔记本即可），补齐现代 AI/Agent 工程师每天离不开的命令行、Git、`uv`、工程化 Python、浮点显存账、HTTP/SSE 与单元测试排错肌肉记忆。

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 工程工具层 | 1 | [`shell-git-uv`](./00a-zero-foundations/shell-git-uv/index.md) | 终端、Git 与 Python 环境 | `[]` | 独立配置 uv 隔离环境，用 Git 完成分支提交回滚，并通过 .env/PATH/锁文件诊断 Kata |
| 1 · 工程工具层 | 2 | [`python-core-eng`](./00a-zero-foundations/python-core-eng/index.md) | Python 工程核心语法 | `[shell-git-uv]` | 用 dataclass、惰性生成器、上下文管理器与重试装饰器写出工程级 Python 模块并全绿通过 |
| 2 · 系统直觉层 | 1 | [`computer-bits-mem`](./00a-zero-foundations/computer-bits-mem/index.md) | 二进制、浮点与存储延迟 | `[python-core-eng]` | 拆解 IEEE-754 FP32/BF16 位布局，手算 7B 模型权重与 KV 显存，并建立 ns→ms 延迟直觉 |
| 2 · 系统直觉层 | 2 | [`http-json-api`](./00a-zero-foundations/http-json-api/index.md) | HTTP、JSON 与模型 API | `[python-core-eng]` | 不依赖第三方 SDK 解析 HTTP/1.1 报文、构造 OpenAI 请求、处理 SSE 拆包与 429 退避策略 |
| 3 · 硬件调试层 | 1 | [`cpu-gpu-mental`](./00a-zero-foundations/cpu-gpu-mental/index.md) | CPU vs GPU 与进程线程 | `[computer-bits-mem]` | 建立 CPU 低延迟 vs GPU 高吞吐与 PCIe 搬运心智模型，掌握线程锁、并发池与子进程隔离 |
| 3 · 硬件调试层 | 2 | [`testing-debugging`](./00a-zero-foundations/testing-debugging/index.md) | 单元测试、日志与排错 | `[http-json-api, cpu-gpu-mental]` | 实现密钥脱敏结构化 JSON 日志、Traceback 根因解析器与基于依赖注入的零网络单元测试 |

---

### 阶段 0B · 数学直觉与手写 LLM（[`00b-llm-from-scratch/`](./00b-llm-from-scratch/README.md) · 6 节点 · `2 → 2 → 2`）
> **起跑定位（20→40）**：吸收 `karpathy/micrograd`、`karpathy/nanoGPT`、`karpathy/nanochat`、`rasbt/LLMs-from-scratch` 与 `Stanford CS336 Assignment 1` 精华，用纯 CPU 从矩阵直觉一路手写出完整现代 Transformer（RMSNorm + SwiGLU + RoPE + GQA）训练与采样闭环，彻底祛魅黑盒。

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 数学微梯度层 | 1 | [`linalg-prob-intuition`](./00b-llm-from-scratch/linalg-prob-intuition/index.md) | 矩阵、概率与交叉熵直觉 | `[]` | 纯 Python 实现矩阵乘、数值稳定 Softmax / Log-Softmax、交叉熵与困惑度并通过单测与溢出故障演练 |
| 1 · 数学微梯度层 | 2 | [`micrograd-autograd`](./00b-llm-from-scratch/micrograd-autograd/index.md) | 手写微梯度自动微分 | `[linalg-prob-intuition]` | 用纯 Python 手写 micrograd 标量 Value DAG 自动微分引擎，通过有限差分与多分支梯度累加校验 |
| 2 · 词元注意力层 | 1 | [`bpe-tokenizer`](./00b-llm-from-scratch/bpe-tokenizer/index.md) | BPE 分词器与词表原理 | `[linalg-prob-intuition]` | 用纯 Python 实现 UTF-8 字节级 BPE 训练、按合并优先级编码与无损解码，并通过压缩率与跨字节单测 |
| 2 · 词元注意力层 | 2 | [`self-attention-rope`](./00b-llm-from-scratch/self-attention-rope/index.md) | 自注意力、掩码与 RoPE | `[micrograd-autograd, bpe-tokenizer]` | 用 PyTorch CPU 实现缩放点积因果自注意力与 RoPE 旋转位置编码，验证相对位置不变性与零未来泄露 |
| 3 · 模型闭环层 | 1 | [`modern-transformer`](./00b-llm-from-scratch/modern-transformer/index.md) | 组装现代 Transformer | `[self-attention-rope]` | 用 PyTorch CPU 组装 Pre-Norm RMSNorm + SwiGLU + GQA 现代 Transformer Decoder 与权重共享 LM 并通过全套结构/因果单测 |
| 3 · 模型闭环层 | 2 | [`mini-llm-train-gen`](./00b-llm-from-scratch/mini-llm-train-gen/index.md) | 最小 LLM 训练与采样 | `[modern-transformer]` | 在纯 CPU 上手写 Warmup+Cosine LR、全局梯度裁剪、Temperature/Top-k/Top-p 采样并跑通最小 LLM 训练与自回归生成闭环 |

---

### 阶段 0C · 双轨系统底层底座（[`00-foundations/`](./00-foundations/README.md) · 8 节点 · `3 → 3 → 2`）
> **按需补课策略（40→55）**：进阶段 1 前先通左支（`python-asyncio → network-sse-rpc`），进阶段 2 沙箱前通中支（`linux-process-mem → container-primitives`），进阶段 3 前通右支（`cpp-memory-cache → pytorch-internals → pytorch-profiler / torch-compile-stack`）。

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 系统并发 | 1 | [`python-asyncio`](./00-foundations/python-asyncio/index.md) | Python 异步并发模型 | `[]` | 手写带 Semaphore 限并发、单任务超时重试与优雅取消的 100 并发异步调度器 |
| 1 · 系统并发 | 2 | [`linux-process-mem`](./00-foundations/linux-process-mem/index.md) | Linux 进程与虚拟内存 | `[]` | 用 strace/vmstat/nvidia-smi 定位进程信号、内存增长与 OOM 行为并写出诊断记录 |
| 1 · 系统并发 | 3 | [`cpp-memory-cache`](./00-foundations/cpp-memory-cache/index.md) | C++ 内存布局与缓存 | `[]` | 复现矩阵行/列遍历与分块 GEMM 基准实验，结合 64B Cache Line 量化解释性能差异 |
| 2 · 协议隔离 | 1 | [`network-sse-rpc`](./00-foundations/network-sse-rpc/index.md) | HTTP/SSE 与 RPC 协议 | `[python-asyncio]` | 手写支持客户端断连即取消后台任务的 SSE 流式接口与最小 JSON-RPC 2.0 帧解析器 |
| 2 · 协议隔离 | 2 | [`container-primitives`](./00-foundations/container-primitives/index.md) | 容器隔离与资源限额 | `[linux-process-mem]` | 用 unshare/Docker 复现 PID/Net 隔离与 cgroups 内存/PIDs 限额触发并记录退出码 |
| 2 · 协议隔离 | 3 | [`pytorch-internals`](./00-foundations/pytorch-internals/index.md) | PyTorch 底层与异步执行 | `[cpp-memory-cache]` | 实测同步/异步 CUDA 计时偏差，并用脚本验证 Stride 零拷贝视图与 Caching Allocator 行为 |
| 3 · 剖析编译 | 1 | [`pytorch-profiler`](./00-foundations/pytorch-profiler/index.md) | Profiler 与编译基础 | `[pytorch-internals]` | 用 torch.profiler 抓取小模型 Trace，在 Perfetto 标出 Launch 空泡并对比 torch.compile 收益 |
| 3 · 剖析编译 | 2 | [`torch-compile-stack`](./00-foundations/torch-compile-stack/index.md) | torch.compile 编译栈 | `[pytorch-internals]` | 实现 FX 图捕获/Graph Break 检测与算子融合 HBM 流量分析器，量化验证融合收益 |

---

### 阶段 1 · Agent Infra 入门（[`01-agent-infra-basics/`](./01-agent-infra-basics/README.md) · 8 节点 · `3 → 3 → 2`）
> **阶段核心参考仓库**：`shareAI-lab/learn-claude-code`、`SWE-agent/mini-swe-agent`、`modelcontextprotocol/python-sdk`、`openai/openai-agents-python`、`google/adk-python`、`huggingface/smolagents`、`letta-ai/letta`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 核心闭环 | 1 | [`agent-loop-fsm`](./01-agent-infra-basics/agent-loop-fsm/index.md) | Agent 循环与状态机 | `[]` | 不依赖框架手写显式状态机 ReAct 循环，支持步数/超时/死循环熔断与流式事件回调 |
| 1 · 核心闭环 | 2 | [`structured-tool-call`](./01-agent-infra-basics/structured-tool-call/index.md) | 工具调用与结构化输出 | `[agent-loop-fsm]` | 用原始 HTTP+SSE 跑通并行 Tool Calling 与 Pydantic 校验失败反馈自动重试 |
| 1 · 核心闭环 | 3 | [`codeact-agent-paradigm`](./01-agent-infra-basics/codeact-agent-paradigm/index.md) | CodeAct 代码行动范式 | `[agent-loop-fsm]` | 实现基于 AST 白名单的安全 CodeAct 执行器，并对比 JSON 工具调用的轮次与 Token 节省 |
| 2 · 协议上下文 | 1 | [`context-compiler`](./01-agent-infra-basics/context-compiler/index.md) | 上下文编译与预算治理 | `[agent-loop-fsm]` | 实现可控 Token 预算的 ContextCompiler，支持大输出外置句柄、摘要压缩并保前缀稳定 |
| 2 · 协议上下文 | 2 | [`mcp-protocol`](./01-agent-infra-basics/mcp-protocol/index.md) | MCP 协议与传输底层 | `[structured-tool-call]` | 基于 stdio JSON-RPC 2.0 手写最小 MCP Client/Server 并跑通能力协商与工具调用 |
| 2 · 协议上下文 | 3 | [`tool-gateway`](./01-agent-infra-basics/tool-gateway/index.md) | 工具网关与权限熔断 | `[structured-tool-call]` | 实现独立 Tool Gateway，具备风险分级、高危审批钩子、令牌桶限流与失败熔断器 |
| 3 · 记忆整合 | 1 | [`hybrid-memory`](./01-agent-infra-basics/hybrid-memory/index.md) | 混合检索与跨会话记忆 | `[context-compiler]` | 用 SQLite FTS5 + 本地向量 + RRF 搭建混合记忆库，在 30 题自建集量化对比 Recall@5 |
| 3 · 记忆整合 | 2 | [`minimal-harness`](./01-agent-infra-basics/minimal-harness/index.md) | 最小 Harness 整合 | `[hybrid-memory, mcp-protocol, tool-gateway]` | 整合状态机、MCP 网关、Context 编译器与记忆库，跑通完整多轮任务端到端冒烟测试 |

---

### 阶段 2 · Agent Infra 进阶（[`02-agent-infra-advanced/`](./02-agent-infra-advanced/README.md) · 10 节点 · `3 → 4 → 3`）
> **阶段核心参考仓库**：`temporalio/sdk-python`、`langchain-ai/langgraph`、`a2aproject/A2A`、`firecracker-microvm/firecracker`、`e2b-dev/e2b`、`opensandbox-group/OpenSandbox`、`google/gvisor`、`browser-use/browser-use`、`langfuse/langfuse`、`UKGovernmentBEIS/inspect_ai`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 可靠编排 | 1 | [`durable-execution`](./02-agent-infra-advanced/durable-execution/index.md) | 持久化执行与断点续跑 | `[]` | 用 SQLite WAL/Checkpoint 实现崩溃续跑与挂起审批，强杀进程重启后零重复调用已完成步骤 |
| 1 · 可靠编排 | 2 | [`multi-agent-orch`](./02-agent-infra-advanced/multi-agent-orch/index.md) | 多 Agent 异步编排 | `[durable-execution]` | 实现 Supervisor-Worker 扇出扇入并发编排，带全局配额背压、独立上下文与单分支容错 |
| 1 · 可靠编排 | 3 | [`a2a-interop-protocol`](./02-agent-infra-advanced/a2a-interop-protocol/index.md) | A2A 跨智能体互操作 | `[multi-agent-orch]` | 手写兼容 A2A 协议的 Agent Card 发现、异步 Task 状态机与 Artifact 交换服务器 |
| 2 · 隔离观测 | 1 | [`otel-tracing`](./02-agent-infra-advanced/otel-tracing/index.md) | OTel 全链路追踪体系 | `[durable-execution, multi-agent-orch]` | 接入兼容 OTel GenAI 语义的 Span 采集，输出含耗时瀑布图与 Token/缓存成本拆解的报告 |
| 2 · 隔离观测 | 2 | [`container-sandbox`](./02-agent-infra-advanced/container-sandbox/index.md) | 容器加固与代码沙箱 | `[]` | 搭建加固 Docker 沙箱服务并通过红队自测（拦住 Fork Bomb、内存炸弹、死循环与断网逃逸） |
| 2 · 隔离观测 | 3 | [`microvm-warmpool`](./02-agent-infra-advanced/microvm-warmpool/index.md) | MicroVM 沙箱与暖池 | `[container-sandbox]` | 完成 Docker/gVisor/Firecracker 隔离架构分析，并实现容器预热暖池对比优化前后 P95 冷启动 |
| 2 · 隔离观测 | 4 | [`browser-computer-use`](./02-agent-infra-advanced/browser-computer-use/index.md) | 浏览器与桌面执行基建 | `[container-sandbox]` | 实现 Accessibility Tree 语义压缩器、坐标 Grounding 校验与有状态浏览器会话池 |
| 3 · 回放评测 | 1 | [`trajectory-replay`](./02-agent-infra-advanced/trajectory-replay/index.md) | 确定性轨迹回放调试 | `[otel-tracing]` | 实现工具录制与离线 Mock 回放引擎，能零副作用复现历史轨迹并完成失败根因分类统计 |
| 3 · 回放评测 | 2 | [`eval-harness-ci`](./02-agent-infra-advanced/eval-harness-ci/index.md) | 自动化评测与回归门禁 | `[trajectory-replay, microvm-warmpool]` | 搭出 20~30 题自动化 Eval Harness，输出 pass@1 / pass^3 / 延迟成本对比表与退化阻断阈值 |
| 3 · 回放评测 | 3 | [`agent-security-redteam`](./02-agent-infra-advanced/agent-security-redteam/index.md) | Agent 安全攻防纵深 | `[eval-harness-ci]` | 实现数据/控制面污点隔离引擎（CaMeL 能力令牌）、Schema Pinning 与红队渗透评测套件 |

---

### 阶段 3 · AI Infra 入门（[`03-ai-infra-basics/`](./03-ai-infra-basics/README.md) · 8 节点 · `2 → 3 → 3`）
> **阶段核心参考仓库**：`stanford-cs336/lectures`、`srush/triton-puzzles`、`linkedin/Liger-Kernel`、`gpu-mode/lectures`、`GeeeekExplorer/nano-vllm`、`sgl-project/mini-sglang`、`vllm-project/vllm`、`flashinfer-ai/flashinfer`、`ggml-org/llama.cpp`、`bojieli/ai-infra-book`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 硬件建模 | 1 | [`gpu-architecture`](./03-ai-infra-basics/gpu-architecture/index.md) | GPU 架构与存储层次 | `[]` | 摸清本机 GPU 的 SM/Warp/Tensor Core/HBM 规格，用微基准实测显存带宽与算力上限 |
| 1 · 硬件建模 | 2 | [`roofline-arithmetic`](./03-ai-infra-basics/roofline-arithmetic/index.md) | Roofline 与推理算术 | `[gpu-architecture]` | 画出本机 GPU Roofline 曲线，定位 VectorAdd/LayerNorm/GEMM/MatVec 瓶颈并算清拐点 |
| 2 · 算子缓存 | 1 | [`kv-cache-phases`](./03-ai-infra-basics/kv-cache-phases/index.md) | 推理两阶段与 KV 账本 | `[roofline-arithmetic]` | 单卡实测有无 KV Cache 的逐 Token 延迟与显存曲线，在固定模型与 memory_allocated 净增量口径下完成公式对账与误差归因 |
| 2 · 算子缓存 | 2 | [`paged-attention`](./03-ai-infra-basics/paged-attention/index.md) | PagedAttention 显存分页 | `[kv-cache-phases]` | 手写带 BlockTable 与空闲块池的迷你分页 KV 管理器，验证碎片消除与 Copy-on-Write |
| 2 · 算子缓存 | 3 | [`triton-kernels`](./03-ai-infra-basics/triton-kernels/index.md) | Triton 算子融合入门 | `[roofline-arithmetic]` | 通关 Triton Puzzles 核心题并单卡手写 Fused Softmax + RMSNorm，实测带宽超越 PyTorch 朴素版 |
| 3 · 调度引擎 | 1 | [`continuous-batching`](./03-ai-infra-basics/continuous-batching/index.md) | 连续批处理与引擎调度 | `[paged-attention]` | 精读 nano-vllm/mini-sglang 调度核心并手写支持动态入队、完成释放与抢占的迭代级调度器 |
| 3 · 调度引擎 | 2 | [`vllm-sglang-lab`](./03-ai-infra-basics/vllm-sglang-lab/index.md) | 单卡推理引擎部署压测 | `[continuous-batching, triton-kernels]` | 在单卡部署 vLLM/SGLang 跑通多并发压测，绘制并发-TTFT-TPOT-吞吐曲线并分析 CUDA Graph 收益 |
| 3 · 调度引擎 | 3 | [`edge-llamacpp-gguf`](./03-ai-infra-basics/edge-llamacpp-gguf/index.md) | 端侧推理与 GGUF 卸载 | `[continuous-batching]` | 实现 GGUF 块量化（Q4_K/Q8_0）编解码、mmap 内存估算与 CPU-GPU MoE 混合卸载调度器 |

---

### 阶段 4 · AI Infra 进阶（[`04-ai-infra-advanced/`](./04-ai-infra-advanced/README.md) · 12 节点 · `4 → 4 → 4`）
> **阶段核心参考仓库**：`jax-ml/scaling-book`、HF *Ultra-Scale Playbook*、`NVIDIA/cutlass`、`Dao-AILab/flash-attention`、`pytorch/torchtitan`、`pytorch/ao`、`NVIDIA/TensorRT-LLM`、`ai-dynamo/dynamo`、`llm-d/llm-d`、`NVIDIA/Megatron-LM`、`deepseek-ai/DeepEP`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 算子显存 | 1 | [`cuda-gemm-opt`](./04-ai-infra-advanced/cuda-gemm-opt/index.md) | CUDA 归约与 GEMM | `[]` | 在单卡/LeetGPU 完成 CUDA 并行归约与 Shared Memory Tiled GEMM，消除 Bank Conflict 并测 GFLOPS |
| 1 · 算子显存 | 2 | [`train-memory-zero`](./04-ai-infra-advanced/train-memory-zero/index.md) | 训练显存账本与 ZeRO | `[]` | 单卡实测 FP32/BF16+AdamW/重计算显存峰值并精确对账，推导出 ZeRO-1/2/3 显存与通信公式 |
| 1 · 算子显存 | 3 | [`chunked-pd-serving`](./04-ai-infra-advanced/chunked-pd-serving/index.md) | 分块预填充与 PD 分离 | `[]` | 拆解 Sarathi-Serve/DistServe 原理，在单卡实测长 Prompt 混合负载下 Chunked Prefill 对 TPOT 的改善 |
| 1 · 算子显存 | 4 | [`data-pipeline-stability`](./04-ai-infra-advanced/data-pipeline-stability/index.md) | 训练数据管线与稳定性 | `[]` | 实现 Sequence Packing 与跨文档块对角因果掩码、Loss Spike/z-loss 检测及 Chinchilla 算力规划器 |
| 2 · 核心算法 | 1 | [`flash-attention`](./04-ai-infra-advanced/flash-attention/index.md) | FlashAttention 实现 | `[cuda-gemm-opt]` | 推导 Online Softmax 并用 Triton 实现简化版 FlashAttention Forward，实测长序列显存与速度优势 |
| 2 · 核心算法 | 2 | [`nccl-3d-parallel`](./04-ai-infra-advanced/nccl-3d-parallel/index.md) | 集合通信与 3D 并行 | `[train-memory-zero]` | 单机多进程手写 Ring-AllReduce 与 Megatron TP 线性层并对齐梯度，写齐 DP/TP/PP 通信计算器 |
| 2 · 核心算法 | 3 | [`quant-spec-decode`](./04-ai-infra-advanced/quant-spec-decode/index.md) | 模型量化与投机解码 | `[chunked-pd-serving]` | 单卡实测 W4A16(AWQ)/FP8 量化在不同 batch 下的收益拐点，并手写拒绝采样验证投机解码无损性 |
| 2 · 核心算法 | 4 | [`blackwell-cute-fp4`](./04-ai-infra-advanced/blackwell-cute-fp4/index.md) | Blackwell、CuTe 与 FP4 | `[cuda-gemm-opt, data-pipeline-stability]` | 实现 CuTe Layout 坐标映射与 Swizzle、MXFP4/NVFP4 块级微缩放量化及 Fused Linear CE 省显存验证 |
| 3 · 扩展剖析 | 1 | [`moe-cp-scaling`](./04-ai-infra-advanced/moe-cp-scaling/index.md) | MoE 专家并行与长上下文 | `[flash-attention, nccl-3d-parallel]` | 拆解 Ring Attention/Ulysses CP 与 DeepSeek-V3 MoE EP/DualPipe 通信掩盖，完成量化成本分析笔记 |
| 3 · 扩展剖析 | 2 | [`nsys-ncu-cluster`](./04-ai-infra-advanced/nsys-ncu-cluster/index.md) | nsys/ncu 剖析与互联 | `[flash-attention, nccl-3d-parallel, quant-spec-decode]` | 单卡注入 4 类典型性能反模式并用 nsys/ncu 逐一抓取定位与修复，输出完整优化前后对照表 |
| 3 · 扩展剖析 | 3 | [`cluster-net-fault-k8s`](./04-ai-infra-advanced/cluster-net-fault-k8s/index.md) | 万卡网络、容错与调度 | `[nccl-3d-parallel, blackwell-cute-fp4]` | 实现 Rail-Optimized Fat-Tree 拓扑延迟模拟、GPU SDC/NCCL 故障诊断、异步检查点与 K8s Gang 调度器 |
| 3 · 扩展剖析 | 4 | [`cluster-routing-epd`](./04-ai-infra-advanced/cluster-routing-epd/index.md) | 集群路由、LoRA 与 EPD | `[quant-spec-decode]` | 实现 Bounded-Load Prefix-Aware 路由器、Multi-LoRA 批合并计算及多模态 EPD 分离扩缩容规划器 |

---

### 阶段 5 · 融合项目 / 实习准备（[`05-capstone-and-internship/`](./05-capstone-and-internship/README.md) · 8 节点 · `3 → 3 → 2`）
> **阶段核心参考仓库**：`sgl-project/sglang`、`LMCache/LMCache`、`kvcache-ai/Mooncake`、`Hanchenli/vllm-continuum`、`mlc-ai/xgrammar`、`volcengine/verl`、`inclusionAI/AReaL`、`THUDM/slime`、`NovaSky-AI/SkyRL`、`meta-pytorch/torchforge`、`PrimeIntellect-ai/prime-rl`

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 硬前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 交叉专题 | 1 | [`agentic-prefix-kv`](./05-capstone-and-internship/agentic-prefix-kv/index.md) | Agent 前缀与 KV 协同 | `[]` | 单卡跑 SGLang/vLLM 压测多轮 Agent 负载，量化 Radix/Prefix Cache 命中与工具等待期 KV 成本 |
| 1 · 交叉专题 | 2 | [`constrained-decoding`](./05-capstone-and-internship/constrained-decoding/index.md) | 语法受限解码引擎 | `[]` | 拆解 XGrammar 掩码重叠原理，手写极简 JSON Schema FSM LogitsProcessor 并实测吞吐开销 |
| 1 · 交叉专题 | 3 | [`agentic-rl-infra`](./05-capstone-and-internship/agentic-rl-infra/index.md) | Agentic RL 基础设施 | `[]` | 精读 verl (HybridFlow) 架构与 3D-HybridEngine 权重重切分，单卡跑通极简多步 Rollout-更新闭环 |
| 2 · 融合实战 | 1 | [`capstone-build`](./05-capstone-and-internship/capstone-build/index.md) | 端到端融合项目落地 | `[agentic-prefix-kv, constrained-decoding]` | 选定 1 个 AI Infra × Agent Infra 融合项目完成架构设计、核心代码与自动化测试，可一键复现 |
| 2 · 融合实战 | 2 | [`infra-sys-design`](./05-capstone-and-internship/infra-sys-design/index.md) | 定量速算与系统设计 | `[agentic-prefix-kv, agentic-rl-infra]` | 沉淀 6 道高频系统设计（高并发推理网关/Agent 沙箱平台/多轮 KV 池化等）完整白板方案与速算卡 |
| 2 · 融合实战 | 3 | [`agent-prod-flywheel`](./05-capstone-and-internship/agent-prod-flywheel/index.md) | 生产灰度与数据飞轮 | `[agentic-rl-infra]` | 实现版本化灰度路由、Shadow Replay 对比器、失败聚类数据飞轮与多租户预算熔断器 |
| 3 · 验收冲刺 | 1 | [`capstone-bench`](./05-capstone-and-internship/capstone-bench/index.md) | 压测复盘与展示站蒸馏 | `[capstone-build]` | 产出融合项目端到端压测报告、Bottleneck Trace 复盘，并整理成公开可复现的技术作品集 |
| 3 · 验收冲刺 | 2 | [`coding-resume-mock`](./05-capstone-and-internship/coding-resume-mock/index.md) | 手撕代码与实习模拟 | `[capstone-bench, infra-sys-design]` | 完成高频手撕题清单（算子/并发/状态机）、简历量化重写与至少 2 轮完整项目深挖模拟面试 |
