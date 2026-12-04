<div align="center">

# AI Infra × Agent Infra: The Definitive 0→100 Open-Source Curriculum & Interactive Textbook

**开源免费 · 0→100 全栈 · DDIA 专著级深读 × 交互仿真 × Red→Green TDD 实战**

[![License: MIT](https://img.shields.io/badge/License-MIT-22c55e.svg)](./LICENSE)
[![Curriculum](https://img.shields.io/badge/Curriculum-8%20Stages%20%C2%B7%2066%20Chapters-2563eb.svg)](./ROADMAP.md)
[![Interactive Simulators](https://img.shields.io/badge/Simulators-26%20Zero--Dep%20(41%20Nodes)-7c3aed.svg)](https://kanzaler123.github.io/ai-infra-study/)
[![TDD Katas](https://img.shields.io/badge/TDD%20Katas-66%20Red%E2%86%92Green%20%2B%20Pyodide-ea580c.svg)](./templates/lab-hardware-guide.md)
[![Live Study Studio 4.0](https://img.shields.io/badge/Study%20Studio%204.0-GitHub%20Pages%20Live-0ea5e9.svg)](https://kanzaler123.github.io/ai-infra-study/)

### 🚀 立即在线开读 & 零安装运行模拟器与 Kata：[**https://kanzaler123.github.io/ai-infra-study/**](https://kanzaler123.github.io/ai-infra-study/)

[🗺️ 8 阶段全局路线图](./ROADMAP.md) · [📚 55 篇顶会论文库](./papers/README.md) · [🧭 46+ 开源标杆映射](./GITHUB_RESOURCES.md) · [⚙️ 硬件分级与 Kata 指南](./templates/lab-hardware-guide.md) · [🤝 参与共建](./CONTRIBUTING.md)

</div>

---

## 一、为什么构建本项目？（Why `ai-infra-study`）

今天学习 **AI Infra（大模型训练与推理底层）** 与 **Agent Infra（智能体运行时、协议、沙箱、评测与安全）**，最大的痛点不是“资料太少”，而是**知识极度割裂**：
- 碎片博客只讲概念口号，一算显存/通信/延迟账本就露馅；
- 框架官方文档只教调 API，遇到线上 KV 抖动、Prefix Cache 失效、事件循环阻塞或沙箱逃逸束手无策；
- 顶会论文与百万行工业仓库（vLLM / SGLang / Megatron-LM / Firecracker / verl）门槛陡峭，新手不知从何剥壳复刻；
- AI Infra 与 Agent Infra 往往割裂授课，但 2025–2026 一线真正稀缺的是能把 **Prefix KV 路由 × 语法受限解码 × 持久化沙箱 × 多轮 Agentic RL** 打通的复合型系统工程师。

**`ai-infra-study` 是一套开源免费、工程严谨、从零直达 Staff 级的交互式专著与实战体系**，由 **66 篇 DDIA 级七大支柱章节** + **Study Studio 4.0 认知倍增引擎** 驱动：

| 维度 | 传统碎片博客 / Awesome 列表 / 框架教程 | **`ai-infra-study`（Study Studio 4.0 开源旗舰体系）** |
| :--- | :--- | :--- |
| **知识深度** | 概念复述、调包 Demo、点到为止 | **66 篇七大支柱专著章节**：`§0` 零基础直觉与常见误区 → `§1` 第一性原理与架构图 → `§2` 形式化数学 + **手算数值推演** + **架构决策树** + **3+ 生产故障战例与排错手册** → `§3` 渐进式生产代码与受控基准 → `§4` 多源融通与**行级源码解剖** → `§5/§6` 分级清单与 Kata → `§7` **6–8 道 Staff 级面试题** |
| **动手验证** | 复制粘贴跑完即忘，强依赖昂贵多卡 GPU | **66 / 66 全节点 Red→Green TDD Kata**：`exercise.py`（红灯作业骨架）+ `test_correctness.py` + `solution.py` + `bugs.py`（真实故障复现）；**全部核心 Kata 支持 Tier 0 纯 CPU 秒级跑通**，在线版内置 **Pyodide WASM 免安装浏览器直接写代码跑测** |
| **直觉建立** | 静态文字配图，难以感受动态拐点 | **26 套零依赖交互式可视化模拟器（覆盖 41 个核心节点）**：实时拖动 Batch / 序列长 / Block Size / 硬件参数，肉眼看清 Roofline、PagedKV、FlashAttention Online Softmax、DualPipe 甘特图、W4A16/投机解码拐点、Prefix 路由、MCP/A2A 帧与 GRPO Mask 偏移 |
| **定量与记忆闭环** | 看完一周全忘，面试白板算错数量级 | **18 类参数化定量速算闯关（Drills Arena）**（±5% 容差自动判分与分步推导）+ **FSRS-4.5 科学间隔复习（支持 Anki 一键导出）** + **闭卷费曼与 AI 苏格拉底考官（Feynman Examiner）** + **225+ 悬浮术语词典** |
| **源码与论文吸收** | 贴一堆 GitHub/arXiv 链接自行摸索 | **46+ GitHub 顶级仓库「源码四件套」**（源码导读路径 + 剥壳复刻 Kata + 压测主张 + 设计取舍卡）+ **55 篇奠基与 2025–2026 前沿论文**单卡最小复现桥梁 |
| **端到端系统沉淀** | 零散脚本，无法写进简历或支撑面试深挖 | 两大渐进式集成工程枢纽：**`mini-llm-stack`**（36 模块 LLM 引擎栈）× **`mini-agent-os`**（36 模块 Agent 运行时 OS），附一键回归验证脚本 |

---

## 二、4 条按角色定制的快速起跑路线（Role-Based Quick-Start Paths）

你不需要从第一页硬啃到最后一页！在线打开 [Study Studio 4.0](https://kanzaler123.github.io/ai-infra-study/) 点击顶栏 **「🧭 3 分钟测我的起跑线」**，或按你的真实背景直接切入：

| 角色画像 | 建议起跑点 | 推荐路径（全无环 DAG） | 预估周期 | 核心收获与出口 |
| :--- | :---: | :--- | :---: | :--- |
| **1. Zero-to-Hero（零基础 / 转行 / 在校生）** | [`阶段 0A`](./00a-zero-foundations/README.md) | `0A → 0B → 0C → (1→2) ∥ (3→4) → 5` | 16–24 周 | 零显卡门槛从 Shell/Git/Python 起跑，亲手写出 Micrograd/BPE/Transformer，完整拿下 AI × Agent 双轨工程底座 |
| **2. Algorithm-to-AI-Infra（算法 / 科研转底层系统）** | [`阶段 0C 右支`](./00-foundations/README.md) → [`阶段 3`](./03-ai-infra-basics/README.md) | `0C(右支) → 3 → 4 → 5(AI×Agent 交叉)` | 8–12 周 | 补齐 C++ Cache、PyTorch 编译栈、`nsys`/`ncu`、Triton/CUDA/CuTe、PagedKV、3D/MoE 并行与推理引擎压测，产出 `mini-llm-stack` |
| **3. Backend-to-Agent-Infra（后端 / 全栈转 Agent 系统）** | [`阶段 0C 左/中支`](./00-foundations/README.md) → [`阶段 1`](./01-agent-infra-basics/README.md) | `0C(左/中支) → 1 → 2 → 3(推理认知) → 5` | 8–12 周 | 从显式状态机、MCP/A2A、Durable WAL、Firecracker 暖池、Browser 基建、OTel、Eval CI 到 CaMeL 安全攻防，产出 `mini-agent-os` |
| **4. Senior & Interview Sprint（资深工程师 / 大厂实习与社招冲刺）** | [`阶段 4`](./04-ai-infra-advanced/README.md) / [`阶段 5`](./05-capstone-and-internship/README.md) | `18 类定量速算 + 55 篇前沿论文 + 阶段 4/5 深水节点 + Feynman 考官` | 3–6 周 | 速刷黑盒盲区（Blackwell FP4 / DeepEP / Continuum / XGrammar / AReaL / 集群容错与 EPD），用 6 道高频系统设计与 A/B 消融项目横扫面试 |

---

## 三、8 阶段 · 66 节点 0→100 全景课程矩阵

完整跨阶段依赖图与 66 节点索引请见 **[`ROADMAP.md`](./ROADMAP.md)**。每个阶段目录均提供独立的 DAG 拓扑图、学习日程、标杆仓库与结业验收标准：

| 阶段 | 能力区间 | 节点数 & 拓扑 | 核心主题与工程交付 | 最低硬件门槛 | 对应集成枢纽 |
| :--- | :---: | :---: | :--- | :---: | :--- |
| **[阶段 0A · 零基础编程与系统启蒙](./00a-zero-foundations/README.md)** | `0 → 20` | 6 节点 (`2→2→2`) | Shell/Git/`uv`、工程化 Python、IEEE-754 与显存账、裸 HTTP/SSE、CPU/GPU 并发、日志与单测 | Tier 0 (纯 CPU) | `mini-agent-os` |
| **[阶段 0B · 数学直觉与手写 LLM](./00b-llm-from-scratch/README.md)** | `20 → 40` | 6 节点 (`2→2→2`) | 矩阵/交叉熵直觉、手写 Micrograd、字节级 BPE、因果自注意力 + RoPE、RMSNorm/SwiGLU/GQA、CPU 训练与采样 | Tier 0 (纯 CPU) | `mini-llm-stack` |
| **[阶段 0C · 双轨系统底层底座](./00-foundations/README.md)** | `40 → 55` | 8 节点 (`3→3→2`) | `asyncio` 并发、HTTP/SSE/JSON-RPC、Linux 虚拟内存、Namespace/cgroups、C++ Cache、PyTorch 底层、`torch.compile` 编译栈 | Tier 0 (单卡更佳) | 双枢纽共享底座 |
| **[阶段 1 · Agent Infra 入门](./01-agent-infra-basics/README.md)** | `55 → 70` | 8 节点 (`3→3→2`) | 显式 ReAct 状态机、原生 Tool Calling、CodeAct、ContextCompiler、MCP 协议底层、Tool Gateway、混合记忆、最小 Harness | Tier 0 (纯 CPU) | `mini-agent-os` |
| **[阶段 2 · Agent Infra 进阶](./02-agent-infra-advanced/README.md)** | `70 → 85` | 10 节点 (`3→4→3`) | Durable WAL 断点续跑、多 Agent 编排、A2A 互操作、OTel 追踪、加固容器、MicroVM 暖池、Browser 基建、轨迹回放、Eval CI、CaMeL 安全攻防 | Tier 0 (Docker/Linux 更佳) | `mini-agent-os` |
| **[阶段 3 · AI Infra 入门](./03-ai-infra-basics/README.md)** | `55 → 70` | 8 节点 (`2→3→3`) | GPU SM/Warp/HBM、Roofline 建模、Prefill/Decode KV 账本、PagedAttention、Triton 融合算子、Continuous Batching、vLLM/SGLang 压测、GGUF 端侧卸载 | Tier 0 Kata / Tier 1 单卡压测 | `mini-llm-stack` |
| **[阶段 4 · AI Infra 进阶](./04-ai-infra-advanced/README.md)** | `70 → 85` | 12 节点 (`4→4→4`) | CUDA Tiled GEMM、FlashAttention、训练数据稳定性、Blackwell CuTe & MXFP4、ZeRO & 3D/MoE 并行、Chunked Prefill & PD、W4A16/FP8/投机解码、`nsys`/`ncu`、万卡容错与 K8s Gang、集群路由与 EPD | Tier 0 Kata / Tier 1–2 GPU | `mini-llm-stack` |
| **[阶段 5 · 跨方向融合与冲刺](./05-capstone-and-internship/README.md)** | `85 → 100` | 8 节点 (`3→3→2`) | Agent Prefix KV 协同（Continuum/Mooncake/LMCache）、XGrammar 受限解码、Agentic RL（verl/AReaL/slime）、灰度数据飞轮、端到端融合 Capstone、6 道系统设计、A/B 压测与模拟面试 | Tier 0–2 灵活适配 | 双枢纽终极融合 |

---

## 四、两大渐进式集成工程枢纽（Capstone Systems）

拒绝做完即扔的碎片玩具——你在 8 个阶段亲手敲出的 66 套 Red→Green Kata，最终会无缝装配成两套可端到端验证的真实系统：

```mermaid
flowchart LR
    subgraph LLM["projects/mini-llm-stack (36 模块)"]
        direction TB
        L1["0B 模型内核: Micrograd + BPE + RoPE + GQA"]
        L2["0C 系统底座: Cache + PyTorch + torch.compile"]
        L3["03 单卡引擎: Roofline + PagedKV + Triton + Batching + GGUF"]
        L4["04 极致扩展: GEMM + FlashAttn + CuTe/FP4 + ZeRO/3D/MoE + PD/EPD"]
        L5["05 融合推理/RL: Prefix TTL + XGrammar + GRPO + Bench"]
        L1 --> L2 --> L3 --> L4 --> L5
    end

    subgraph AGENT["projects/mini-agent-os (36 模块)"]
        direction TB
        A0["0A 工程地基: Shell/uv + Python + Bits + HTTP/SSE + Test"]
        A1["0C 并发隔离: asyncio + SSE/RPC + Linux MM + cgroups"]
        A2["01 Harness 核心: FSM + Tool/CodeAct + MCP + Context + Memory"]
        A3["02 生产运行时: Durable WAL + A2A + MicroVM + Browser + OTel + Eval + CaMeL"]
        A4["05 协同与飞轮: Prefix Router + Constrained + RL + Flywheel + Capstone"]
        A0 --> A1 --> A2 --> A3 --> A4
    end

    L5 <-->|"AI Infra × Agent Infra 黄金交叉"| A4
```

- **[`projects/mini-llm-stack/`](./projects/mini-llm-stack/README.md)**：36 模块端到端 LLM 推理与后训练引擎栈，一键盘点与回归：`python projects/mini-llm-stack/verify_stack.py`
- **[`projects/mini-agent-os/`](./projects/mini-agent-os/README.md)**：36 模块端到端生产级 Agent 运行时操作系统，一键盘点与回归：`python projects/mini-agent-os/verify_os.py`

---

## 五、Study Studio 4.0 核心能力一览

| 认知引擎模块 | 规模与特性 | 解决的核心学习痛点 |
| :--- | :--- | :--- |
| **真·四层认知视图（L0–L3）** | 66/66 节点全覆盖 | 新手从 `L0` 5 分钟直觉 + 3 大常见误区无痛起步；老手一键直切 `L2` 生产代码与 `L3` 源码论文深水区 |
| **26 套交互式可视化模拟器** | 零依赖 · 覆盖 **41 个核心节点** | 涵盖 IEEE-754/MXFP4 位拆解、Micrograd DAG、Attention+RoPE、64B Cache Line、MMU/cgroups OOM、TorchDynamo Graph Break、Online Softmax、ZeRO/4D 显存、DualPipe+MoE、W4A16/投机解码、PD/EPD 路由、MCP/A2A 帧、Context 预算、MicroVM 暖池、GRPO Loss Mask 等 |
| **66 套 Red→Green TDD Kata** | 本地隔离 Runner + **在线 Pyodide WASM** | 初始红灯（`exercise.py`）→ 动手转绿 → 跑 `bugs.py` 复现线上故障 → 对照 `solution.py` 复盘；零 GPU 即可本地/浏览器全通 |
| **18 类定量速算闯关** | 参数化动态出题 · ±5% 自动判分 | 覆盖 KV 显存、Roofline 拐点、Decode 带宽墙、Paged 碎片、ZeRO/3D 通信、Ring-AllReduce、MoE 单专家 Batch、W4A16 拐点、投机解码、Little's Law、Agent 延迟与成本、Prefix Cache 节省等 |
| **FSRS-4.5 + 闭卷费曼考官** | 三要素记忆调度 + Anki `.tsv` 导出 | 自动聚合全部 `§7` 面试题与公式；离线 Rubric 覆盖度打分 + 可选对接本地 Ollama / OpenAI 兼容接口进行苏格拉底追问（Key 仅存浏览器不落盘） |
| **225+ 悬浮词典 & 46+ 源码四件套** | 全站划词/悬停释义 + **55 篇论文映射** | 阅读讲义遇生词零跳转秒懂；每座顶流开源仓库均配备 Code Tour、剥壳 Kata、压测主张与架构取舍卡 |

---

## 六、快速开始（在线免装 / 本地 Study Studio 4.0）

### 方式 A：零安装在线学习（推荐首次体验）

直接访问 GitHub Pages 托管的 **[Study Studio 4.0 在线版](https://kanzaler123.github.io/ai-infra-study/)**——完整包含 8 阶段 DAG、66 篇七大支柱章节、26 套交互模拟器、18 类定量速算、FSRS-4.5 复习、闭卷费曼考官、225+ 悬浮词典，以及 **浏览器 Pyodide WASM 免安装运行 Python/NumPy Kata**。

### 方式 B：本地克隆运行完整读写版 Study Studio 4.0 & 终端 Kata

> 前置环境：Node.js `>= 20`（建议 22）与 Python `>= 3.10`（纯 CPU 即可跑通全部 66 套核心 Kata）。

```bash
# 1. 克隆仓库并安装 Study Studio 依赖
git clone https://github.com/kanzaler123/ai-infra-study.git
cd ai-infra-study
npm --prefix studio ci

# 2. 启动本地读写版 Study Studio 4.0（Windows 也可直接双击 start-studio.cmd）
npm run studio
# 浏览器打开 http://127.0.0.1:4322
```

### 常用开发、实验与校验命令

```bash
# 列出全部 66 个可运行 Red→Green Kata 及其四件套状态
python scripts/run-labs.py --list

# 1) 跑你自己的 exercise.py（记录 labs/.lab-status.json 个人掌握进度）
python scripts/run-labs.py --node paged-attention
python scripts/run-labs.py --stage 03-ai-infra-basics

# 2) 运行生产故障注入演练（bugs.py），亲眼复现真实线上事故
python scripts/run-labs.py --node paged-attention --mode bugs --no-record

# 3) 验证官方参考实现（solution.py）100% 绿灯（绝不覆盖个人通关记录）
python scripts/run-labs.py --node paged-attention --mode solution --no-record

# 4) 全局校验 8 阶段 66 节点 DAG、Frontmatter、L0 与 Lab 契约（要求 0 错误 0 警告）
npm run validate

# 5) 构建纯静态 Web 站点至 dist/（GitHub Pages CI 同款命令）
npm run build:web

# 6) 盘点两大集成工程枢纽的端到端通关进度
python projects/mini-llm-stack/verify_stack.py
python projects/mini-agent-os/verify_os.py
```

---

## 七、仓库结构速览

```text
ai-infra-study/
├── README.md                      # 项目旗舰门面、4 条角色路线与快速启动
├── ROADMAP.md                     # 8 阶段 66 节点（0→100）全局 DAG 路线图与跳级诊断表
├── CONTRIBUTING.md                # 开源贡献指南与七大支柱专著章节规范
├── LICENSE                        # MIT 开源许可协议
├── GITHUB_RESOURCES.md            # 46+ 顶流开源书/名校课/工业仓库 → 66 节点溯源映射
├── PROGRESS.md                    # 66 节点学习进度台账模板
│
├── 00a-zero-foundations/          # 阶段 0A：零基础编程与系统启蒙（6 节点 · 0→20）
├── 00b-llm-from-scratch/          # 阶段 0B：数学直觉与手写 LLM（6 节点 · 20→40）
├── 00-foundations/                # 阶段 0C：双轨系统底层底座（8 节点 · 40→55）
├── 01-agent-infra-basics/         # 阶段 1：Agent Infra 入门（8 节点）
├── 02-agent-infra-advanced/       # 阶段 2：Agent Infra 进阶（10 节点）
├── 03-ai-infra-basics/            # 阶段 3：AI Infra 入门（8 节点）
├── 04-ai-infra-advanced/          # 阶段 4：AI Infra 进阶（12 节点）
├── 05-capstone-and-internship/    # 阶段 5：跨方向融合与实习冲刺（8 节点）
│
├── projects/                      # 两大渐进式集成工程枢纽
│   ├── mini-llm-stack/            # 36 模块端到端 LLM 引擎栈 + verify_stack.py
│   └── mini-agent-os/             # 36 模块端到端 Agent 运行时 OS + verify_os.py
│
├── papers/                        # 55 篇核心奠基与 2025–2026 前沿论文精读与复现库
├── templates/                     # 概念笔记 / 论文精读 / 四级硬件适配指南 / 发布模板
├── studio/                        # Study Studio 4.0（26 套模拟器 / 18 类速算 / FSRS / 考官 / Pyodide）
└── scripts/                       # DAG 拓扑校验（validate-workspace.mjs）与子进程隔离 Lab Runner
```

每个知识节点目录采用完全一致的工程契约：

```text
<stage>/<node-id>/
├── index.md          # YAML Frontmatter + 七大支柱专著章节（§0–§7）
├── notes/            # 学习笔记、手算推导草稿与排错复盘区
└── labs/
    ├── README.md            # 实验目标与 Red→Green 操作说明
    ├── exercise.py          # 待亲手补全的 Kata 作业骨架（初始 TODO 红灯）
    ├── solution.py          # 100% 绿灯参考实现
    ├── test_correctness.py  # 契约单测（通过 LAB_TARGET=exercise|solution 切换）
    └── bugs.py              # 真实生产故障注入演练脚本
```

---

## 八、参与共建与开源协议（Contributing & License）

- **欢迎共建**：无论你是修正一处数学公式、补充一个线上踩坑战例、强化一道 TDD Kata，还是贡献全新的零依赖交互式模拟器，请阅读 **[`CONTRIBUTING.md`](./CONTRIBUTING.md)** 了解七大支柱章节标准与 PR 校验流程。
- **硬件友好**：不知道手头笔记本能跑哪些实验？请查看 **[`templates/lab-hardware-guide.md`](./templates/lab-hardware-guide.md)**（Tier 0 纯 CPU 到 Tier 3 多卡集群的完整平滑过渡策略）。
- **开源协议**：本项目以 **[MIT License](./LICENSE)** 开源发布，欢迎自由学习、教学引用、二次开发与社区共建。如果这套体系帮你打通了 AI Infra 或 Agent Infra 的关键心智模型，欢迎点亮右上角 **Star** 并分享给同路人！
