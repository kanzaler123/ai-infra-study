<div align="center">

# AI Infra & Agent Infra 学习指南

从计算机基础到大模型训推与 Agent 运行时的开源工程笔记、实验与交互式学习站

[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e.svg)](./LICENSE)
[![Curriculum](https://img.shields.io/badge/Curriculum-8%20Stages%20%C2%B7%2066%20Chapters-2563eb.svg)](./ROADMAP.md)
[![Simulators](https://img.shields.io/badge/Simulators-26%20Interactive%20Tools-7c3aed.svg)](https://kanzaler123.github.io/ai-infra-study/)
[![Labs](https://img.shields.io/badge/Labs-66%20Testable%20Exercises-ea580c.svg)](./templates/lab-hardware-guide.md)
[![Live Site](https://img.shields.io/badge/Online%20Reader-GitHub%20Pages-0ea5e9.svg)](https://kanzaler123.github.io/ai-infra-study/)

**在线阅读与交互练习**：[https://kanzaler123.github.io/ai-infra-study/](https://kanzaler123.github.io/ai-infra-study/)

[学习路线图](./ROADMAP.md) · [论文阅读列表](./papers/README.md) · [开源项目索引](./GITHUB_RESOURCES.md) · [实验硬件说明](./templates/lab-hardware-guide.md) · [参与贡献](./CONTRIBUTING.md)

</div>

---

## 项目简介

学 **AI Infra（大模型训练与推理底层）** 和 **Agent Infra（智能体运行时、协议、沙箱、评测与安全）** 时，常见的困扰不是资料太少，而是内容太散：
- 概念文章通常只讲名词，碰到显存、通信或延迟估算依然无从下手；
- 框架文档偏重 API 用法，遇到 KV Cache 抖动、Prefix Cache 失效、事件循环阻塞或沙箱隔离问题时很难定位根因；
- 论文与工业级仓库（如 vLLM、SGLang、Megatron-LM、Firecracker、verl）代码量大，直接啃源码门槛偏高；
- AI Infra 和 Agent Infra 往往分开讲，但实际落地里最常遇到的是跨层问题——例如多轮 Agent 的 Prefix KV 协同、语法受限解码、持久化沙箱与多轮 Agentic RL。

这个仓库尝试把这两条技术线收拢成一套连贯的开源学习材料：**8 个阶段、66 篇长文讲义**，每章配套可运行的 Python 测试实验，并附带一个开箱即用的网页阅读与练习工作台（Study Studio）。

## 仓库里有什么

| 模块 | 内容与规模 | 说明 |
| :--- | :--- | :--- |
| **66 篇结构化章节** | 覆盖 8 个阶段，全文约 340 万字 | 每章按统一结构编写：直觉与误区 → 工程痛点与架构图 → 数学原理、手算算例、选型权衡与线上排障案例 → 可运行代码 → 开源源码导读与论文对照 → 掌握清单、实验与自检题 |
| **66 套可运行测试实验** | 每章均含 `exercise.py`、`test_correctness.py`、`solution.py`、`bugs.py` | 采用先看失败测试再补全实现的方式（TDD），并附带故障复现脚本；全部核心实验均可在普通 CPU 笔记本上运行，在线版支持浏览器内通过 Pyodide 直接跑测试 |
| **26 个交互式模拟器** | 零第三方依赖，覆盖 41 个章节 | 实时调参观察 IEEE-754/FP4 位布局、Micrograd 计算图、Attention/RoPE、CPU Cache Line、MMU/cgroups、Roofline、PagedKV、Online Softmax、ZeRO/4D 显存、DualPipe/MoE、投机解码、Prefix 路由、MCP/A2A 帧、MicroVM 暖池、GRPO Loss Mask 等 |
| **练习与复习工具** | 18 类定量计算题 + FSRS 复习 + 230+ 术语词典 | 支持显存/带宽/通信/成本随机出题与分步核对、按间隔复习算法整理自检题（可导出 Anki）、阅读时悬浮查看术语解释，并可选接入自定义模型接口做口述问答练习 |
| **源码与论文整理** | 46+ 开源项目导读 + 55 篇核心论文 | 对标 vLLM、SGLang、FlashAttention、Megatron-LM、verl、OpenHands、Firecracker 等仓库梳理核心模块路径与取舍，并按章节关联经典与 2025–2026 前沿论文 |
| **两个综合练习项目** | [`mini-llm-stack`](./projects/mini-llm-stack/README.md) & [`mini-agent-os`](./projects/mini-agent-os/README.md) | 将各阶段分散的实验模块分别串成一套最小 LLM 推理/训练栈（36 模块）与一套最小 Agent 运行时（36 模块），附端到端回归脚本 |

---

## 按背景选择起点

不必从第一章按顺序硬读到底。可以在 [在线学习站](https://kanzaler123.github.io/ai-infra-study/) 点击左侧 **「起点自测」** 定位合适位置，或直接参考下表切入：

| 背景 | 建议起点 | 推荐顺序 | 参考周期 | 重点内容 |
| :--- | :---: | :--- | :---: | :--- |
| **零基础 / 转行 / 在校学生** | [`阶段 0A`](./00a-zero-foundations/README.md) | `0A → 0B → 0C → (1→2) ∥ (3→4) → 5` | 16–24 周 | 从 Shell/Git/Python 与浮点显存基础起步，手写 Micrograd、BPE 和 Transformer，再进入双轨系统内容 |
| **算法 / 模型背景转 AI Infra** | [`阶段 0C 右支`](./00-foundations/README.md) → [`阶段 3`](./03-ai-infra-basics/README.md) | `0C(右支) → 3 → 4 → 5` | 8–12 周 | 补齐 C++ 缓存、PyTorch 底层与 `torch.compile`，深入 Triton/CUDA、PagedKV、分布式并行与推理服务优化 |
| **后端 / 全栈背景转 Agent Infra** | [`阶段 0C 左/中支`](./00-foundations/README.md) → [`阶段 1`](./01-agent-infra-basics/README.md) | `0C(左/中支) → 1 → 2 → 3(基础) → 5` | 8–12 周 | 覆盖显式状态机、MCP/A2A、Durable WAL、容器与 MicroVM 沙箱、浏览器自动化、OTel 追踪、Eval CI 与安全防线 |
| **有系统基础 / 查漏与面试准备** | [`阶段 4`](./04-ai-infra-advanced/README.md) / [`阶段 5`](./05-capstone-and-internship/README.md) | `定量速算 + 阶段 4/5 专题 + 系统设计` | 3–6 周 | 聚焦 Blackwell FP4、DeepEP、PD/EPD 分离、XGrammar、Agentic RL 与 6 道系统设计定量推演 |

---

## 8 阶段 · 66 章课程目录

完整跨阶段依赖图与全部 66 章索引见 **[`ROADMAP.md`](./ROADMAP.md)**。每个阶段目录下均有独立的 `README.md` 说明前置依赖、学习顺序和验收标准：

| 阶段 | 范围 | 章节与层级 | 主要内容 | 实验硬件要求 | 关联项目 |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **[阶段 0A · 零基础编程与系统启蒙](./00a-zero-foundations/README.md)** | `0 → 20` | 6 章 (`2→2→2`) | Shell/Git/`uv`、工程化 Python、二进制/浮点与显存、HTTP/SSE、CPU vs GPU、日志与单测 | 纯 CPU | `mini-agent-os` |
| **[阶段 0B · 数学直觉与手写 LLM](./00b-llm-from-scratch/README.md)** | `20 → 40` | 6 章 (`2→2→2`) | 矩阵与交叉熵、手写 Micrograd、字节级 BPE、自注意力与 RoPE、现代 Transformer、CPU 训练与采样 | 纯 CPU | `mini-llm-stack` |
| **[阶段 0C · 双轨系统底层底座](./00-foundations/README.md)** | `40 → 55` | 8 章 (`3→3→2`) | `asyncio` 并发、HTTP/SSE/JSON-RPC、Linux 进程与虚拟内存、Namespace/cgroups、C++ Cache、PyTorch 底层、`torch.compile` | 纯 CPU（单卡更佳） | 共享底座 |
| **[阶段 1 · Agent Infra 入门](./01-agent-infra-basics/README.md)** | `55 → 70` | 8 章 (`3→3→2`) | 显式 ReAct 状态机、原生 Tool Calling、CodeAct、ContextCompiler、MCP 协议、Tool Gateway、混合记忆、最小 Harness | 纯 CPU | `mini-agent-os` |
| **[阶段 2 · Agent Infra 进阶](./02-agent-infra-advanced/README.md)** | `70 → 85` | 10 章 (`3→4→3`) | Durable WAL 断点续跑、多 Agent 编排、A2A 互操作、OTel 追踪、加固容器、MicroVM 暖池、浏览器基建、轨迹回放、Eval CI、安全攻防 | 纯 CPU（Docker/Linux 更佳） | `mini-agent-os` |
| **[阶段 3 · AI Infra 入门](./03-ai-infra-basics/README.md)** | `55 → 70` | 8 章 (`2→3→3`) | GPU 架构、Roofline 模型、Prefill/Decode KV 账本、PagedAttention、Triton 算子融合、Continuous Batching、vLLM/SGLang 压测、GGUF 端侧推理 | 纯 CPU 实验 / 单卡压测 | `mini-llm-stack` |
| **[阶段 4 · AI Infra 进阶](./04-ai-infra-advanced/README.md)** | `70 → 85` | 12 章 (`4→4→4`) | CUDA GEMM、FlashAttention、训练数据稳定性、Blackwell CuTe & FP4、ZeRO/3D/MoE 并行、Chunked Prefill & PD、量化与投机解码、`nsys`/`ncu`、集群容错与 K8s、路由与 EPD | 纯 CPU 实验 / 单卡或云 GPU | `mini-llm-stack` |
| **[阶段 5 · 跨方向融合与实践](./05-capstone-and-internship/README.md)** | `85 → 100` | 8 章 (`3→3→2`) | Agent Prefix KV 协同、XGrammar 受限解码、Agentic RL（verl/AReaL/slime）、灰度数据飞轮、端到端融合项目、系统设计、压测复盘与面试准备 | 纯 CPU 至单卡灵活适配 | 融合项目 |

---

## 两个综合练习项目

各阶段的实验代码并非相互孤立，最终可以汇总到 `projects/` 下的两套端到端练习项目里统一检验：

```mermaid
flowchart LR
    subgraph LLM["projects/mini-llm-stack (36 模块)"]
        direction TB
        L1["0B 模型内核: Micrograd + BPE + RoPE + GQA"]
        L2["0C 系统底座: Cache + PyTorch + torch.compile"]
        L3["03 单卡引擎: Roofline + PagedKV + Triton + Batching + GGUF"]
        L4["04 集群扩展: GEMM + FlashAttn + CuTe/FP4 + ZeRO/3D/MoE + PD/EPD"]
        L5["05 融合与 RL: Prefix TTL + XGrammar + GRPO + Bench"]
        L1 --> L2 --> L3 --> L4 --> L5
    end

    subgraph AGENT["projects/mini-agent-os (36 模块)"]
        direction TB
        A0["0A 工程基础: Shell/uv + Python + Bits + HTTP/SSE + Test"]
        A1["0C 并发隔离: asyncio + SSE/RPC + Linux MM + cgroups"]
        A2["01 Harness 核心: FSM + Tool/CodeAct + MCP + Context + Memory"]
        A3["02 生产运行时: Durable WAL + A2A + MicroVM + Browser + OTel + Eval + Security"]
        A4["05 协同与飞轮: Prefix Router + Constrained + RL + Flywheel + Capstone"]
        A0 --> A1 --> A2 --> A3 --> A4
    end

    L5 <-->|"AI Infra × Agent Infra 交叉融合"| A4
```

- **[`projects/mini-llm-stack/`](./projects/mini-llm-stack/README.md)**：36 模块最小 LLM 推理与训练栈，检验命令：`python projects/mini-llm-stack/verify_stack.py`
- **[`projects/mini-agent-os/`](./projects/mini-agent-os/README.md)**：36 模块最小 Agent 运行时，检验命令：`python projects/mini-agent-os/verify_os.py`

---

## 快速开始

### 1. 直接在线阅读

打开 GitHub Pages 静态站即可直接浏览全部 66 篇章节、交互模拟器、定量计算题、术语词典和浏览器端 Python 实验（Pyodide）：

[https://kanzaler123.github.io/ai-infra-study/](https://kanzaler123.github.io/ai-infra-study/)

### 2. 本地运行工作台与实验

> 环境要求：Node.js `>= 20`（推荐 22）、Python `>= 3.10`（纯 CPU 即可跑完全部 66 套核心实验）。

```bash
# 克隆仓库并安装网页工作台依赖
git clone https://github.com/kanzaler123/ai-infra-study.git
cd ai-infra-study
npm --prefix studio ci

# 启动本地学习工作台（Windows 也可直接运行 start-studio.cmd）
npm run studio
# 打开 http://127.0.0.1:4322
```

### 常用命令

```bash
# 查看全部 66 个可运行实验
python scripts/run-labs.py --list

# 运行个人练习 exercise.py（按节点或按阶段）
python scripts/run-labs.py --node paged-attention
python scripts/run-labs.py --stage 03-ai-infra-basics

# 运行故障复现脚本 bugs.py
python scripts/run-labs.py --node paged-attention --mode bugs --no-record

# 核对参考实现 solution.py（不覆盖个人进度记录）
python scripts/run-labs.py --node paged-attention --mode solution --no-record

# 校验 8 阶段 66 节点依赖图与文档结构
npm run validate

# 构建静态站点至 dist/
npm run build:web

# 检查两个综合练习项目的整体通过情况
python projects/mini-llm-stack/verify_stack.py
python projects/mini-agent-os/verify_os.py
```

---

## 目录结构

```text
ai-infra-study/
├── README.md                      # 项目说明、阅读起点与常用命令
├── ROADMAP.md                     # 8 阶段 66 节点依赖图与详细目录
├── CONTRIBUTING.md                # 贡献指南与章节编写规范
├── LICENSE                        # MIT License
├── GITHUB_RESOURCES.md            # 46+ 开源书、公开课与工业仓库索引
├── PROGRESS.md                    # 学习进度记录模板
│
├── 00a-zero-foundations/          # 阶段 0A：零基础编程与系统启蒙（6 章）
├── 00b-llm-from-scratch/          # 阶段 0B：数学直觉与手写 LLM（6 章）
├── 00-foundations/                # 阶段 0C：双轨系统底层底座（8 章）
├── 01-agent-infra-basics/         # 阶段 1：Agent Infra 入门（8 章）
├── 02-agent-infra-advanced/       # 阶段 2：Agent Infra 进阶（10 章）
├── 03-ai-infra-basics/            # 阶段 3：AI Infra 入门（8 章）
├── 04-ai-infra-advanced/          # 阶段 4：AI Infra 进阶（12 章）
├── 05-capstone-and-internship/    # 阶段 5：跨方向融合与实践（8 章）
│
├── projects/                      # 两个综合练习项目（mini-llm-stack / mini-agent-os）
├── papers/                        # 55 篇论文阅读笔记与索引
├── templates/                     # 笔记模板、论文模板与硬件分级说明
├── studio/                        # 本地与静态版网页学习工作台
└── scripts/                       # 依赖图校验、文档审计与实验运行脚本
```

每个章节目录遵循统一的四件套实验约定：

```text
<stage>/<node-id>/
├── index.md          # 章节正文（§0–§7）
├── notes/            # 个人笔记与推导草稿目录
└── labs/
    ├── README.md            # 实验说明
    ├── exercise.py          # 待补全的练习代码
    ├── solution.py          # 参考实现
    ├── test_correctness.py  # 单元测试（通过 LAB_TARGET=exercise|solution 切换）
    └── bugs.py              # 常见故障复现脚本
```

---

## 参与贡献与开源协议

- 欢迎提交 Issue 或 PR：无论是勘误公式与错别字、补充真实排障案例、完善单元测试，还是新增交互模拟器，都可参考 [`CONTRIBUTING.md`](./CONTRIBUTING.md)。
- 硬件配置参考见 [`templates/lab-hardware-guide.md`](./templates/lab-hardware-guide.md)（从纯 CPU 笔记本到单卡及多卡环境的实验对照）。
- 本项目采用 **[MIT License](./LICENSE)** 开源，可自由阅读、二次整理和用于教学。如果对你有帮助，欢迎点一个 Star。
