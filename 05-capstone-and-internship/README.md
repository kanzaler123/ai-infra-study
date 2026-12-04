# 阶段 5 · 跨方向融合交付与实习冲刺（Capstone, AI×Agent Convergence & Interview Sprint）

> **阶段定位（能力区间 `85 → 100`）**：全套课程的终极汇合与变现收口——将前 4 个阶段积累的 **AI Infra** 与 **Agent Infra** 深度融合成稀缺的 **A × B 黄金交叉壁垒**（多轮 Agent Prefix KV 协同、语法受限解码引擎、多轮沙箱 Agentic RL 基础设施与生产灰度数据飞轮），亲手落地并端到端压测一个**可一键复现的简历级融合项目**，最终完成 **6 道高频定量系统设计 + 手撕原语 + 简历量化重构与模拟面试**（同时完成 [`projects/mini-llm-stack/`](../projects/mini-llm-stack/README.md) 与 [`projects/mini-agent-os/`](../projects/mini-agent-os/README.md) 两大集成工程枢纽的终极合拢）。

---

## 一、阶段学习目标与核心工程能力

完成本阶段后，你将从“懂理论、刷过题的学习者”彻底蜕变为具备**高辨识度开源作品集 + 量化压测证据 + Staff 级系统设计表达力**的实战型 AI/Agent Infra 工程师：

1. **AI Infra × Agent Infra 三大黄金交叉壁垒**：
   - **Agent Prefix KV 协同（Continuum / Mooncake / LMCache / CacheBlend）**：量化多轮工具调用停顿期（1–10 s）KV 缓存“立即驱逐重算 vs TTL 保活 vs DRAM 分层卸载”的延迟与显存收益拐点；
   - **语法受限解码引擎（XGrammar / Outlines / Jump-Forward）**：理解词表预处理（上下文无关掩码缓存）、下推自动机（PDA）状态栈与 CPU–GPU 异步掩码重叠，手写 JSON Schema FSM `LogitsProcessor` 实现零重试合规输出；
   - **多轮 Agentic RL 基础设施（verl / AReaL / slime / SkyRL / torchforge）**：打通 HybridEngine 权重重切分、异步可中断 Rollout + Staleness 裁剪、Observation Loss Masking 与 GRPO 组相对优势更新闭环；
2. **线上灰度治理与数据飞轮**：亲手实现版本化灰度路由（Canary）、Shadow Replay 离线对照、线上失败轨迹聚类数据飞轮与多租户预算熔断器；
3. **简历级端到端 Capstone 与控制变量消融压测**：完成一个融合 AI×Agent 机制的完整工程，产出具备 Bootstrap 置信区间、Bottleneck Trace 剖析与 A/B 消融对照表的硬核工程报告；
4. **大厂实习与社招冲刺闭环**：沉淀 6 道高频白板系统设计（高并发推理网关 / Agent 安全沙箱平台 / 多轮 KV 池化 / 千卡训练容错 / 多轮 Agentic RL 系统 / 端到端评估与灰度平台）完整定量速算方案，攻克高频手撕原语（Online Softmax / LRU Prefix / 令牌桶 / 异步重试调度）并完成量化简历重写与模拟面试。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：
  - 建议已完成 [`02-agent-infra-advanced`](../02-agent-infra-advanced/README.md) 与 [`04-ai-infra-advanced`](../04-ai-infra-advanced/README.md)（或至少完成各自对应主轨核心节点）；
  - 资深工程师做面试冲刺时，可直接从本阶段切入，并通过 Study Studio 4.0 的 **18 类定量速算闯关** 与 **闭卷费曼考官** 反向回补前序薄弱节点。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（8/8 核心 Kata 全覆盖）**：全部 8 个节点的 Red→Green TDD Kata（链式前缀哈希与 Continuum KV TTL 调度、JSON Grammar FSM 位掩码与 Jump-Forward、多轮 GRPO Observation Mask & Schulman KL、灰度路由与 Shadow Replay、定量容量估算引擎、Bootstrap A/B 消融门禁、面试手撕四件套）均可在纯 CPU 秒级通关！
  - **Tier 1 · 单张消费级 NVIDIA GPU（RTX 3090/4090，强烈推荐用于 Capstone 真机压测）**：单卡挂 SGLang/vLLM + LMCache 实测多轮工具停顿 Prefix Cache 消融、开启 XGrammar JSON 约束的真实吞吐开销、以及 0.5B/1.5B 模型最小 GRPO 多步工具 Rollout 闭环。
  - **Tier 2 · 云端单卡 A100/H100（可选）**：用于为你的 Capstone 采集 8B/14B 模型在真实高并发下的 TTFT / TPOT / Goodput 权威压测报告与 Perfetto/`nsys` Trace 截图。

---

## 三、阶段内 DAG 拓扑（8 节点 · 3 层 · `3 → 3 → 2`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 交叉专题层 (stageOrder: 1)"]
        N1["01 · Agent 前缀与 KV 协同<br/>agentic-prefix-kv"]
        N2["02 · 语法受限解码引擎<br/>constrained-decoding"]
        N3["03 · Agentic RL 基础设施<br/>agentic-rl-infra"]
    end

    subgraph R2["第 2 层 · 融合实战层 (stageOrder: 2)"]
        N4["04 · 端到端融合项目落地<br/>capstone-build"]
        N5["05 · 定量速算与系统设计<br/>infra-sys-design"]
        N8["06 · 生产灰度与数据飞轮<br/>agent-prod-flywheel"]
    end

    subgraph R3["第 3 层 · 验收冲刺层 (stageOrder: 3)"]
        N6["07 · 压测复盘与展示站蒸馏<br/>capstone-bench"]
        N7["08 · 手撕代码与实习模拟<br/>coding-resume-mock"]
    end

    N1 --> N4
    N2 --> N4
    N1 --> N5
    N3 --> N5
    N3 --> N8
    N4 --> N6
    N6 --> N7
    N5 --> N7
```

### 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 交叉专题 | 1 | [`agentic-prefix-kv`](./agentic-prefix-kv/index.md) | Agent 前缀与 KV 协同 | `[]` | 单卡跑 SGLang/vLLM 压测多轮 Agent 负载，量化 Radix/Prefix Cache 命中与工具等待期 KV 成本 |
| 1 · 交叉专题 | 2 | [`constrained-decoding`](./constrained-decoding/index.md) | 语法受限解码引擎 | `[]` | 拆解 XGrammar 掩码重叠原理，手写极简 JSON Schema FSM `LogitsProcessor` 并实测吞吐开销 |
| 1 · 交叉专题 | 3 | [`agentic-rl-infra`](./agentic-rl-infra/index.md) | Agentic RL 基础设施 | `[]` | 精读 verl (HybridFlow) 架构与 3D-HybridEngine 权重重切分，单卡跑通极简多步 Rollout-更新闭环 |
| 2 · 融合实战 | 1 | [`capstone-build`](./capstone-build/index.md) | 端到端融合项目落地 | `[agentic-prefix-kv, constrained-decoding]` | 选定 1 个 AI Infra × Agent Infra 融合项目完成架构设计、核心代码与自动化测试，可一键复现 |
| 2 · 融合实战 | 2 | [`infra-sys-design`](./infra-sys-design/index.md) | 定量速算与系统设计 | `[agentic-prefix-kv, agentic-rl-infra]` | 沉淀 6 道高频系统设计（高并发推理网关/Agent 沙箱平台/多轮 KV 池化等）完整白板方案与速算卡 |
| 2 · 融合实战 | 3 | [`agent-prod-flywheel`](./agent-prod-flywheel/index.md) | 生产灰度与数据飞轮 | `[agentic-rl-infra]` | 实现版本化灰度路由、Shadow Replay 对比器、失败聚类数据飞轮与多租户预算熔断器 |
| 3 · 验收冲刺 | 1 | [`capstone-bench`](./capstone-bench/index.md) | 压测复盘与展示站蒸馏 | `[capstone-build]` | 产出融合项目端到端压测报告、Bottleneck Trace 复盘，并整理成公开可复现的技术作品集 |
| 3 · 验收冲刺 | 2 | [`coding-resume-mock`](./coding-resume-mock/index.md) | 手撕代码与实习模拟 | `[capstone-bench, infra-sys-design]` | 完成高频手撕题清单（算子/并发/状态机）、简历量化重写与至少 2 轮完整项目深挖模拟面试 |

---

## 四、建议学习节奏（3 周面试冲刺 vs 6 周深度作品集打磨）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 面试冲刺版** | 临近秋招/春招/实习面试，需在短时间内拉满项目深挖与系统设计战斗力 | **2.5–3 周**（每天 2.5 小时） | Week 1：速通第 1 层三大交叉专题 + 刷爆 18 类定量速算闯关；Week 2：精练 `infra-sys-design` 6 大白板设计 + `agent-prod-flywheel` + 重构现有项目压测证据（`capstone-bench`）；Week 3：`coding-resume-mock` 手撕白板原语 + 2 轮闭卷模拟深挖 |
| **Deep-Dive 标杆作品集版** | 希望从零打磨出一个能直接放上 GitHub 置顶、经得起面试官连环追问的融合工程 | **4–6 周**（每天 2 小时） | Week 1–2：吃透 `agentic-prefix-kv`、`constrained-decoding`、`agentic-rl-infra` 与 `agent-prod-flywheel` 并跑通真机单卡复现；Week 3–4：独立落地 `capstone-build` 并完成 `capstone-bench` 控制变量消融压测与架构文；Week 5–6：通关 `infra-sys-design` 与 `coding-resume-mock` 完成全面冲刺 |

```bash
# 1. 阶段 5 全量 Kata 验收与故障演练
python scripts/run-labs.py --stage 05-capstone-and-internship
python scripts/run-labs.py --stage 05-capstone-and-internship --mode bugs --no-record
python scripts/run-labs.py --stage 05-capstone-and-internship --mode solution --no-record

# 2. 两大渐进式集成工程枢纽终极全栈回归（36 + 36 模块）
python projects/mini-llm-stack/verify_stack.py
python projects/mini-agent-os/verify_os.py
```

---

## 五、本阶段融通的 2025–2026 前沿开源仓库与顶会论文

| 前沿方向 | 标杆开源仓库 | 对应顶会论文（详见 [`papers/README.md`](../papers/README.md)） | 对应节点 |
| :--- | :--- | :--- | :--- |
| **Agentic Prefix KV 与分级池化** | [`Hanchenli/vllm-continuum`](https://github.com/Hanchenli/vllm-continuum) · [`LMCache/LMCache`](https://github.com/LMCache/LMCache) · [`kvcache-ai/Mooncake`](https://github.com/kvcache-ai/Mooncake) · [`YaoJiayi/CacheBlend`](https://github.com/YaoJiayi/CacheBlend) · [`sgl-project/sglang`](https://github.com/sgl-project/sglang) · [`microsoft/ParrotServe`](https://github.com/microsoft/ParrotServe) | **Continuum**（PVLDB '26）· **Mooncake**（FAST '25）· **CacheBlend**（EuroSys '25 Best Paper）· **LMCache**（2025）· **Parrot**（OSDI '24） | `agentic-prefix-kv`、`capstone-build`、`infra-sys-design` |
| **高速语法受限解码** | [`mlc-ai/xgrammar`](https://github.com/mlc-ai/xgrammar) · [`dottxt-ai/outlines`](https://github.com/dottxt-ai/outlines) · [`sgl-project/sglang`](https://github.com/sgl-project/sglang) | **XGrammar**（2024）· **SGLang Jump-Forward**（NeurIPS '24） | `constrained-decoding`、`capstone-build` |
| **大规模 Agentic RL 后训练系统** | [`volcengine/verl`](https://github.com/volcengine/verl) · [`inclusionAI/AReaL`](https://github.com/inclusionAI/AReaL) · [`THUDM/slime`](https://github.com/THUDM/slime) · [`NovaSky-AI/SkyRL`](https://github.com/NovaSky-AI/SkyRL) · [`meta-pytorch/torchforge`](https://github.com/meta-pytorch/torchforge) · [`PrimeIntellect-ai/prime-rl`](https://github.com/PrimeIntellect-ai/prime-rl) · [`OpenRLHF/OpenRLHF`](https://github.com/OpenRLHF/OpenRLHF) | **HybridFlow / verl**（EuroSys '25）· **AReaL**（NeurIPS '25）· **DeepSeek-R1**（2025） | `agentic-rl-infra`、`infra-sys-design` |
| **灰度飞轮、压测与面试沉淀** | [`langfuse/langfuse`](https://github.com/langfuse/langfuse) · [`NVIDIA/SkillEvaluator`](https://github.com/NVIDIA/SkillEvaluator) · [`0xA1M/tiny-inference`](https://github.com/0xA1M/tiny-inference) · [`Imironman123/llm-interview-notes`](https://github.com/Imironman123/llm-interview-notes) · [`ChanChiChoi/llm-from-zero-to-interview`](https://github.com/ChanChiChoi/llm-from-zero-to-interview) | 工业级 A/B 消融统计与工程评审实践 | `agent-prod-flywheel`、`capstone-bench`、`coding-resume-mock` |

---

## 六、最终全栈结业验收标准（毕业门槛）

当你满足以下 5 项硬指标时，意味着你已完整走完 **`ai-infra-study` 0→100 全部 8 个阶段 · 66 个节点**，具备一线 AI Infra / Agent Infra 团队的独立交付与架构对话能力：

- [ ] **阶段 5 全部 8/8 TDD Kata 全绿**，且亲手复现过 `agentic-prefix-kv`（TTL 过短/过长退化）、`constrained-decoding`（FSM 死状态与掩码泄漏）、`agentic-rl-infra`（Observation Mask 错位与 Off-by-1 移位）等致命线上事故；
- [ ] **两大集成枢纽全绿亮灯**：`python projects/mini-llm-stack/verify_stack.py`（36 模块）与 `python projects/mini-agent-os/verify_os.py`（36 模块）目标轨道全部通过；
- [ ] **18 类定量速算全部达标**：在 Study Studio 4.0 **Drills Arena** 随机抽考任意题型均可 2 分钟内误差 ≤ 5% 独立算清并口述推导；
- [ ] **可公开复现的融合项目与压测报告**：拥有至少 1 个端到端 AI×Agent 融合项目仓库，附一键复现脚本、控制变量 A/B 消融表格（含 TTFT / TPOT / 吞吐 / 准确率 / 成本与置信区间）以及真实 Trace 根因剖析；
- [ ] **6 道白板系统设计 + 2 轮全真模拟面试闭环**：在 `infra-sys-design` 与 `coding-resume-mock` 完成白板方案与量化简历重写，能从硬件指标、源码机制、线上故障战例三个维度从容应对面试官 5 层连环追问。
