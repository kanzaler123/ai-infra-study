# 阶段 2 · Agent Infra 进阶（Agent Infra Advanced）

> **阶段定位（能力区间 `70 → 85`）**：把阶段 1 的单机最小 Harness 升级为**高可靠、强隔离、可观测、可回放、抗攻击的生产级 Agent 基础设施**——全面攻克持久化断点续跑、多 Agent 扇出编排、A2A 跨组织互操作、容器加固与 Firecracker MicroVM 暖池、浏览器/桌面执行基建、OTel GenAI 追踪、确定性轨迹回放、CI 评测门禁与 CaMeL 纵深安全攻防（构成 [`projects/mini-agent-os/`](../projects/mini-agent-os/README.md) 的 **Layer 3 生产运行时**）。

---

## 一、阶段学习目标与核心工程能力

完成本阶段后，你将具备大厂 Agent Platform / Runtime Infra 核心研发所需的全套生产级工程能力：

1. **持久化执行与分布式编排**：用 SQLite WAL + Checkpoint + 幂等键（Idempotency Key）实现进程强杀零重复调用续跑与人工审批挂起恢复；搭建带全局背压、独立上下文与单分支容错的 Supervisor-Worker 多 Agent 并发编排器；实现兼容 **A2A（Agent2Agent）** 规范的 Agent Card 发现与异步 Task 协议；
2. **多租户强安全隔离与执行基建**：亲手加固 Docker 沙箱挡住 Fork Bomb / OOM / 死循环 / Egress 逃逸；定量对比容器 vs gVisor vs Firecracker MicroVM 隔离边界并实现亚百毫秒 P95 冷启动预热暖池；掌握 Browser / Computer-Use 场景下的 Accessibility Tree 语义压缩、坐标 Grounding 校验与有状态会话池治理；
3. **全链路观测、零副作用回放与 CI 回归门禁**：按 OTel GenAI 语义规范输出 Trace 瀑布图与缓存/Token 成本账单；构建工具录制与离线 Mock 确定性回放引擎；搭建 20–30 题沙箱终态单测 Eval Harness，量化 `pass@1` 与 `pass^k` 一致性并落地 CI 回归阻断；
4. **Agent 纵深安全攻防（Red Teaming & CaMeL）**：超越脆弱的“Prompt 防御”，实现基于能力令牌（Capability Tokens）的数据面/控制面污点隔离引擎、MCP Schema Pinning 与自动化红队渗透测试套件。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：
  - 核心轨道承接 [`01-agent-infra-basics`](../01-agent-infra-basics/README.md)（全部 8 节点）；
  - 进入第 2 层沙箱分支（`container-sandbox → microvm-warmpool`）前，需先完成 [`00-foundations`](../00-foundations/README.md) 中支（`linux-process-mem → container-primitives`）。
- **跳级自查**：已有成熟分布式后端经验的同学，可快速过完 `durable-execution` 与 `otel-tracing` 的 Kata，把主要精力集中在 `microvm-warmpool`、`browser-computer-use`、`eval-harness-ci` 与 `agent-security-redteam` 等 Agent 专属深水区。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（10/10 核心 Kata 全覆盖）**：所有 10 个节点的 `exercise.py`、`test_correctness.py` 与 `bugs.py` 均可零 GPU、离线秒级跑通（无需本地 KVM/Firecracker 硬件虚拟化即可通过沙箱策略引擎与暖池仿真 Kata 吃透全部核心机制）。
  - **Tier 1 · 本机 Linux / WSL2 + Docker（推荐加餐）**：用于在 `container-sandbox` 真机执行红队逃逸测试（`--cap-drop=ALL`、`--pids-limit`、`--network=none`、`--read-only`）与容器暖池 P95 实测。

---

## 三、阶段内 DAG 拓扑（10 节点 · 3 层 · `3 → 4 → 3`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 可靠编排层 (stageOrder: 1)"]
        N1["01 · 持久化执行与断点续跑<br/>durable-execution"]
        N2["02 · 多 Agent 异步编排<br/>multi-agent-orch"]
        N8["03 · A2A 跨智能体互操作<br/>a2a-interop-protocol"]
        N1 --> N2
        N2 --> N8
    end

    subgraph R2["第 2 层 · 隔离观测层 (stageOrder: 2)"]
        N3["04 · OTel 全链路追踪体系<br/>otel-tracing"]
        N4["05 · 容器加固与代码沙箱<br/>container-sandbox"]
        N5["06 · MicroVM 沙箱与暖池<br/>microvm-warmpool"]
        N9["07 · 浏览器与桌面执行基建<br/>browser-computer-use"]
        N4 --> N5
        N4 --> N9
    end

    subgraph R3["第 3 层 · 回放评测层 (stageOrder: 3)"]
        N6["08 · 确定性轨迹回放调试<br/>trajectory-replay"]
        N7["09 · 自动化评测与回归门禁<br/>eval-harness-ci"]
        N10["10 · Agent 安全攻防纵深<br/>agent-security-redteam"]
        N6 --> N7
        N7 --> N10
    end

    N1 --> N3
    N2 --> N3
    N3 --> N6
    N5 --> N7
```

### 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 可靠编排 | 1 | [`durable-execution`](./durable-execution/index.md) | 持久化执行与断点续跑 | `[]` | 用 SQLite WAL/Checkpoint 实现崩溃续跑与挂起审批，强杀进程重启后零重复调用已完成步骤 |
| 1 · 可靠编排 | 2 | [`multi-agent-orch`](./multi-agent-orch/index.md) | 多 Agent 异步编排 | `[durable-execution]` | 实现 Supervisor-Worker 扇出扇入并发编排，带全局配额背压、独立上下文与单分支容错 |
| 1 · 可靠编排 | 3 | [`a2a-interop-protocol`](./a2a-interop-protocol/index.md) | A2A 跨智能体互操作 | `[multi-agent-orch]` | 手写兼容 A2A 协议的 Agent Card 发现、异步 Task 状态机与 Artifact 交换服务器 |
| 2 · 隔离观测 | 1 | [`otel-tracing`](./otel-tracing/index.md) | OTel 全链路追踪体系 | `[durable-execution, multi-agent-orch]` | 接入兼容 OTel GenAI 语义的 Span 采集，输出含耗时瀑布图与 Token/缓存成本拆解的报告 |
| 2 · 隔离观测 | 2 | [`container-sandbox`](./container-sandbox/index.md) | 容器加固与代码沙箱 | `[]` | 搭建加固 Docker 沙箱服务并通过红队自测（拦住 Fork Bomb、内存炸弹、死循环与断网逃逸） |
| 2 · 隔离观测 | 3 | [`microvm-warmpool`](./microvm-warmpool/index.md) | MicroVM 沙箱与暖池 | `[container-sandbox]` | 完成 Docker/gVisor/Firecracker 隔离架构分析，并实现容器预热暖池对比优化前后 P95 冷启动 |
| 2 · 隔离观测 | 4 | [`browser-computer-use`](./browser-computer-use/index.md) | 浏览器与桌面执行基建 | `[container-sandbox]` | 实现 Accessibility Tree 语义压缩器、坐标 Grounding 校验与有状态浏览器会话池 |
| 3 · 回放评测 | 1 | [`trajectory-replay`](./trajectory-replay/index.md) | 确定性轨迹回放调试 | `[otel-tracing]` | 实现工具录制与离线 Mock 回放引擎，能零副作用复现历史轨迹并完成失败根因分类统计 |
| 3 · 回放评测 | 2 | [`eval-harness-ci`](./eval-harness-ci/index.md) | 自动化评测与回归门禁 | `[trajectory-replay, microvm-warmpool]` | 搭出 20~30 题自动化 Eval Harness，输出 `pass@1` / `pass^3` / 延迟成本对比表与退化阻断阈值 |
| 3 · 回放评测 | 3 | [`agent-security-redteam`](./agent-security-redteam/index.md) | Agent 安全攻防纵深 | `[eval-harness-ci]` | 实现数据/控制面污点隔离引擎（CaMeL 能力令牌）、Schema Pinning 与红队渗透评测套件 |

---

## 四、建议学习节奏（Fast-Track 速通 vs Deep-Dive 深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 速通版** | 有生产后端与容器基础，目标快速补齐 Agent 生产底座 | **1.5–2 周**（每天 2 小时） | Week 1：并行推进「左线编排观测」（`durable → multi-agent → a2a → otel`）与「右线安全沙箱」（`container-sandbox → microvm-warmpool → browser-computer-use`）；Week 2：收口 `trajectory-replay → eval-harness-ci → agent-security-redteam` |
| **Deep-Dive 深潜版** | 准备冲击大厂 Agent Platform / 安全沙箱 / Eval Infra 岗位 | **3–4 周**（每天 1.5–2 小时） | 每 2–3 天吃透 1 个节点，精读 Temporal / LangGraph / Firecracker / E2B / OpenSandbox / Inspect AI 源码剖析，完整跑通 10 套 Kata 与生产故障战例，配合 FSRS-4.5 与闭卷费曼考官巩固全部 `§7` Staff 级题目 |

```bash
# 阶段 2 一键运行练习测试、故障复现与参考实现校验
python scripts/run-labs.py --stage 02-agent-infra-advanced
python scripts/run-labs.py --stage 02-agent-infra-advanced --mode bugs --no-record
python scripts/run-labs.py --stage 02-agent-infra-advanced --mode solution --no-record
```

---

## 五、本阶段融通的标杆开源仓库与顶会论文

| 来源 | 类型 | 对应节点 | 本阶段已吸收的核心架构与研究精华 |
| :--- | :---: | :--- | :--- |
| **[`temporalio/sdk-python`](https://github.com/temporalio/sdk-python)** & **[`langchain-ai/langgraph`](https://github.com/langchain-ai/langgraph)** | 持久化工作流标杆 | `durable-execution`、`multi-agent-orch`、`trajectory-replay` | Event History 确定性 Replay、SQLite/PG Checkpointer 表结构、Interrupt/Resume 与 Time-Travel 分叉 |
| **[`a2aproject/A2A`](https://github.com/a2aproject/A2A)** | 跨智能体协议标准 | `a2a-interop-protocol` | Agent Card 能力发现、异步长任务状态机（`submitted/working/input-required/completed`）与 Artifact 交换 |
| **[`firecracker-microvm/firecracker`](https://github.com/firecracker-microvm/firecracker)**（**NSDI 2020**）· **[`e2b-dev/e2b`](https://github.com/e2b-dev/e2b)** · **[`opensandbox-group/OpenSandbox`](https://github.com/opensandbox-group/OpenSandbox)** · **[`google/gvisor`](https://github.com/google/gvisor)** | 隔离沙箱标杆与论文 | `container-sandbox`、`microvm-warmpool` | KVM MicroVM 硬件虚拟化、Sentry 用户态内核拦截、~65–125 ms 内存快照恢复、预热暖池与凭据代理 |
| **[`browser-use/browser-use`](https://github.com/browser-use/browser-use)** · **[`microsoft/playwright`](https://github.com/microsoft/playwright)** · **[`OpenHands/OpenHands`](https://github.com/OpenHands/OpenHands)**（**ICLR 2025**） | 执行环境与平台 | `browser-computer-use`、`container-sandbox`、`multi-agent-orch` | Accessibility Tree 压缩降 10× Token、视觉坐标 Grounding 防偏与高并发沙箱事件流调度 |
| **[`langfuse/langfuse`](https://github.com/langfuse/langfuse)** · **[`Arize-ai/phoenix`](https://github.com/Arize-ai/phoenix)** · **[`pydantic/logfire`](https://github.com/pydantic/logfire)** | OTel 可观测标杆 | `otel-tracing`、`trajectory-replay` | OpenTelemetry GenAI Semantic Conventions、父子 Span 成本归因与异步轨迹采集 |
| **[`UKGovernmentBEIS/inspect_ai`](https://github.com/UKGovernmentBEIS/inspect_ai)** · **[`sierra-research/tau-bench`](https://github.com/sierra-research/tau-bench)** · **SWE-bench（ICLR 2024）** · **CaMeL（2025）** · **Anthropic *Multi-Agent Research* / *Demystifying Evals*** | 评测与安全论文/工具 | `eval-harness-ci`、`agent-security-redteam` | 终态验证（Execution-based Eval）、`pass@k` vs `pass^k` 生产可靠性鸿沟、数据/控制面双 LLM 污点隔离与工具投毒防护 |

---

## 六、阶段结业验收标准与下游衔接

### 结业验收清单（满足全部 4 项即可进军 Stage 5 融合交付与 AI Infra 联动）

- [ ] **10/10 TDD Kata 全绿**：`python scripts/run-labs.py --stage 02-agent-infra-advanced` 全部 10 个节点 `[PASS]`，并完成全部 `bugs.py` 故障注入演练；
- [ ] **生产事故推演达标**：能独立解释 ① 为何“非幂等扣款/发邮件工具”在进程崩溃重启时必须配发确定性 `idempotency_key`；② 为何多租户运行不可信代码不能只靠普通 Docker 容器（共享内核攻击面）；③ 为什么 `pass@3 = 85%` 的 Agent 上线后却让用户频频投诉（`pass^3` 仅 ~35% 的一致性崩塌）；④ 为何单靠 System Prompt 警告“忽略网页指令”挡不住 Indirect Prompt Injection，必须靠 CaMeL 能力污点隔离；
- [ ] **架构选型清晰**：能针对不同场景（单租户内网工具 / 多租户 SaaS 代码执行 / 长耗时 GUI 自动化）画出合理的隔离层 + 暖池容量 + 追踪回放 + CI 门禁架构；
- [ ] **集成枢纽 Layer 3 点亮**：运行 `python projects/mini-agent-os/verify_os.py`，确认 Layer 3（生产运行时）10/10 模块全部绿灯。

### 下游衔接

- **汇合 [`05-capstone-and-internship`](../05-capstone-and-internship/README.md)**：将本阶段的生产级 Agent 运行时与底层 AI Infra 深度打通——在 `agentic-prefix-kv` 治理多轮等待期 KV 缓存，在 `agentic-rl-infra` 用你的沙箱 Verifier 驱动多轮 GRPO 后训练，在 `agent-prod-flywheel` 补齐线上灰度与数据飞轮，最终落盘简历级端到端 Capstone！
- **双轨互补**：如尚未学习底层推理引擎，强烈推荐并行切入 [`03-ai-infra-basics`](../03-ai-infra-basics/README.md)，成为真正懂 GPU 显存与推理调度的复合型 Agent Infra 工程师。
