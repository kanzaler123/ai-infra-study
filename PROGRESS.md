# 学习进度台账（PROGRESS · 8 阶段 66 节点 0→100 全栈体系）

> **状态约定**（与每个节点 `index.md` 的 `status` 字段及 `GEMINI.md` 保持一致）：  
> - `todo`：未开始（前置未全完成时由校验脚本自动推导为 `locked`，前置全完成则推导为 `unlocked`）  
> - `learning`：正在攻克（建议同时不超过 2 个节点）  
> - `mastered`：已达成 `deliverable` 验收目标、`exercise.py` 自动测试全绿并通过过关自检题  
> - 运行 `node scripts/validate-workspace.mjs` 可一键校验 **8 个阶段全部 66 个节点** 的全局 DAG 拓扑、L0 直觉卡片与 Lab 契约；运行 `python scripts/run-labs.py` 可跑全量 Red→Green Kata 测试。

---

## 一、全量节点进度表（66 / 66）

### 阶段 0A · 零基础编程与系统启蒙（6 节点 · 0→20 起跑梯）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `shell-git-uv` | 终端、Git 与 Python 环境 | `todo` | 否 | 零基础第 1 站 |
| `python-core-eng` | Python 工程核心语法 | `todo` | 否 | 工程基础 |
| `computer-bits-mem` | 二进制、浮点与存储延迟 | `todo` | 否 | 0B 数学与显存前置 |
| `http-json-api` | HTTP、JSON 与模型 API | `todo` | 否 | Agent / Serving API 前置 |
| `cpu-gpu-mental` | CPU vs GPU 与进程线程 | `todo` | 否 | 硬件与并发直觉 |
| `testing-debugging` | 单元测试、日志与排错 | `todo` | 否 | Red→Green 工程习惯 |

### 阶段 0B · 数学直觉与手写 LLM（6 节点 · 20→40 起跑梯）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `linalg-prob-intuition` | 矩阵、概率与交叉熵直觉 | `todo` | 否 | 消除公式恐惧 |
| `micrograd-autograd` | 手写微梯度自动微分 | `todo` | 否 | 看透反向传播 DAG |
| `bpe-tokenizer` | BPE 分词器与词表原理 | `todo` | 否 | 纯 Python 字节级 BPE |
| `self-attention-rope` | 自注意力、掩码与 RoPE | `todo` | 否 | 因果掩码与旋转位置编码 |
| `modern-transformer` | 组装现代 Transformer | `todo` | 否 | RMSNorm + SwiGLU + GQA |
| `mini-llm-train-gen` | 最小 LLM 训练与采样 | `todo` | 否 | CPU 端到端训练与生成 |

### 阶段 0C · 双轨系统底层底座（8 节点 · 40→55）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `python-asyncio` | Python 异步并发模型 | `todo` | 否 | 阶段 1 前置 |
| `linux-process-mem` | Linux 进程与虚拟内存 | `todo` | 否 | 阶段 2 沙箱前置 |
| `cpp-memory-cache` | C++ 内存布局与缓存 | `todo` | 否 | 阶段 3 前置 |
| `network-sse-rpc` | HTTP/SSE 与 RPC 协议 | `todo` | 否 | 阶段 1 前置 |
| `container-primitives` | 容器隔离与资源限额 | `todo` | 否 | 阶段 2 沙箱前置 |
| `pytorch-internals` | PyTorch 底层与异步执行 | `todo` | 否 | 阶段 3 前置 |
| `pytorch-profiler` | Profiler 与编译基础 | `todo` | 否 | 阶段 3 前置 |
| `torch-compile-stack` | torch.compile 编译栈 | `todo` | 否 | TorchDynamo / AOTAutograd / Inductor |

### 阶段 1 · Agent Infra 入门（8 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `agent-loop-fsm` | Agent 循环与状态机 | `todo` | 否 | |
| `structured-tool-call` | 工具调用与结构化输出 | `todo` | 否 | |
| `codeact-agent-paradigm` | CodeAct 代码行动范式 | `todo` | 否 | AST 沙箱代码行动 vs JSON 工具调用 |
| `context-compiler` | 上下文编译与预算治理 | `todo` | 否 | |
| `mcp-protocol` | MCP 协议与传输底层 | `todo` | 否 | |
| `tool-gateway` | 工具网关与权限熔断 | `todo` | 否 | |
| `hybrid-memory` | 混合检索与跨会话记忆 | `todo` | 否 | |
| `minimal-harness` | 最小 Harness 整合 | `todo` | 否 | |

### 阶段 2 · Agent Infra 进阶（10 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `durable-execution` | 持久化执行与断点续跑 | `todo` | 否 | |
| `multi-agent-orch` | 多 Agent 异步编排 | `todo` | 否 | |
| `a2a-interop-protocol` | A2A 跨智能体互操作 | `todo` | 否 | Agent Card / 异步 Task 状态机 |
| `otel-tracing` | OTel 全链路追踪体系 | `todo` | 否 | |
| `container-sandbox` | 容器加固与代码沙箱 | `todo` | 否 | |
| `microvm-warmpool` | MicroVM 沙箱与暖池 | `todo` | 否 | |
| `browser-computer-use` | 浏览器与桌面执行基建 | `todo` | 否 | AXTree 语义压缩 / Grounding / 会话池 |
| `trajectory-replay` | 确定性轨迹回放调试 | `todo` | 否 | |
| `eval-harness-ci` | 自动化评测与回归门禁 | `todo` | 否 | |
| `agent-security-redteam` | Agent 安全攻防纵深 | `todo` | 否 | CaMeL 污点隔离 / Schema Pinning |

### 阶段 3 · AI Infra 入门（8 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `gpu-architecture` | GPU 架构与存储层次 | `todo` | 否 | |
| `roofline-arithmetic` | Roofline 与推理算术 | `todo` | 否 | |
| `kv-cache-phases` | 推理两阶段与 KV 账本 | `todo` | 否 | |
| `paged-attention` | PagedAttention 显存分页 | `todo` | 否 | |
| `triton-kernels` | Triton 算子融合入门 | `todo` | 否 | |
| `continuous-batching` | 连续批处理与引擎调度 | `todo` | 否 | |
| `vllm-sglang-lab` | 单卡推理引擎部署压测 | `todo` | 否 | |
| `edge-llamacpp-gguf` | 端侧推理与 GGUF 卸载 | `todo` | 否 | Q4_K / Q8_0 / mmap / MoE 混合卸载 |

### 阶段 4 · AI Infra 进阶（12 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `cuda-gemm-opt` | CUDA 归约与 GEMM | `todo` | 否 | |
| `train-memory-zero` | 训练显存账本与 ZeRO | `todo` | 否 | |
| `chunked-pd-serving` | 分块预填充与 PD 分离 | `todo` | 否 | |
| `data-pipeline-stability` | 训练数据管线与稳定性 | `todo` | 否 | Sequence Packing / z-loss / Scaling Laws |
| `flash-attention` | FlashAttention 实现 | `todo` | 否 | |
| `nccl-3d-parallel` | 集合通信与 3D 并行 | `todo` | 否 | |
| `quant-spec-decode` | 模型量化与投机解码 | `todo` | 否 | |
| `blackwell-cute-fp4` | Blackwell、CuTe 与 FP4 | `todo` | 否 | CuTe Swizzle / MXFP4 / Fused Linear CE |
| `moe-cp-scaling` | MoE 专家并行与长上下文 | `todo` | 否 | |
| `nsys-ncu-cluster` | nsys/ncu 剖析与互联 | `todo` | 否 | |
| `cluster-net-fault-k8s` | 万卡网络、容错与调度 | `todo` | 否 | Fat-Tree / SDC 诊断 / Gang Scheduling |
| `cluster-routing-epd` | 集群路由、LoRA 与 EPD | `todo` | 否 | Prefix-Aware Routing / Multi-LoRA / EPD |

### 阶段 5 · 融合项目 / 实习准备（8 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `agentic-prefix-kv` | Agent 前缀与 KV 协同 | `todo` | 否 | 含 TTL 保活 Kata |
| `constrained-decoding` | 语法受限解码引擎 | `todo` | 否 | 含 FSM + Jump-Forward Kata |
| `agentic-rl-infra` | Agentic RL 基础设施 | `todo` | 否 | 含 GRPO + Obs Mask Kata + 8 框架横评 |
| `capstone-build` | 端到端融合项目落地 | `todo` | 否 | 含 Serving Pipeline Kata |
| `infra-sys-design` | 定量速算与系统设计 | `todo` | 否 | 含定量计算库 Kata |
| `agent-prod-flywheel` | 生产灰度与数据飞轮 | `todo` | 否 | Canary / Shadow Replay / 失败聚类飞轮 |
| `capstone-bench` | 压测复盘与展示站蒸馏 | `todo` | 否 | 含 A/B 消融门禁 Kata |
| `coding-resume-mock` | 手撕代码与实习模拟 | `todo` | 否 | 含四件套手撕 Kata |

---

## 二、学习日志（按时间倒序追加）

### 3.0 终极全栈升级 · 8 阶段 66 节点 + Study Studio 3.0 认知倍增引擎落盘
- 新增 **11 个 2025–2026 前沿硬核节点**（`torch-compile-stack`、`codeact-agent-paradigm`、`a2a-interop-protocol`、`browser-computer-use`、`agent-security-redteam`、`edge-llamacpp-gguf`、`data-pipeline-stability`、`blackwell-cute-fp4`、`cluster-net-fault-k8s`、`cluster-routing-epd`、`agent-prod-flywheel`），并深度扩充 `agentic-rl-infra` 的 8 框架横评，实现知识零盲区。
- 构建 **Study Studio 3.0** 认知倍增全栈：新增 **15 个交互式底层模拟器**（累计 20 套独立模拟器覆盖 30 个节点，并全量同步至 Astro 展示站）、**FSRS-4.5 科学间隔复习与 Anki TSV 导出**、**12 类随机化定量速算闯关**、**闭卷费曼与 AI 苏格拉底考官**、**GitHub Pages 静态浏览器 Pyodide WASM 零配置运行器**、**107 条全栈术语悬浮词典** 与 **36+ 顶级开源项目四件套深度吸收卡**。

### 2.0 升级 · 8 阶段 55 节点（0→100）学习体系落盘
- 新增 **阶段 0A（零基础编程与系统启蒙，6 节点）** 与 **阶段 0B（数学直觉与手写 LLM，6 节点）**，彻底打通纯零基础到工业级 AI Infra × Agent Infra 的完整起跑梯。
- 全部 55 个节点均配备 `## 0. 5 分钟零基础直觉` 卡片与 Red→Green TDD Kata（`exercise.py` / `solution.py` / `bugs.py` / `test_correctness.py`），并建立 [`projects/mini-llm-stack/`](./projects/mini-llm-stack/README.md) 与 [`projects/mini-agent-os/`](./projects/mini-agent-os/README.md) 两大渐进式集成工程枢纽。

### 1.0 初始化 · 六阶段 43 节点 DAG 工作台落盘
- 综合 GitHub 高星开源仓库、名校公开课与工程论文，完成 6 阶段 43 个知识节点的细粒度 DAG 拓扑编排（严格遵守展示端分层、行宽、无环与验收门禁契约）。
