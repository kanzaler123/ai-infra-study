# 阶段 1 · Agent Infra 入门（Agent Infra Basics）

> **阶段定位（能力区间 `55 → 70`）**：彻底脱离黑盒编排框架，用纯 Python + 异步工程亲手搭起生产级 Agent 运行时的核心底座——显式状态机、原始协议 Tool Calling、CodeAct 安全代码执行、前缀友好的上下文编译器、MCP 传输底层、工具安全网关与混合检索记忆，并最终整合为一个端到端可跑的 **Minimal Agent Harness**（对应 [`projects/mini-agent-os/`](../projects/mini-agent-os/README.md) 的 **Layer 2 核心 Harness**）。

---

## 一、阶段学习目标与核心工程能力

完成本阶段后，你将彻底看透 Claude Code / OpenAI Agents SDK / Google ADK / Smolagents 等主流框架底层在做什么，并具备从零设计企业级单机 Agent Runtime 的能力：

1. **显式有限状态机（FSM）设计**：告别无限 `while True` 递归调用，用显式状态迁移、步数/Token/时间三重硬预算与死循环哈希检测构建可控 ReAct 循环；
2. **协议级结构化工具调用与 CodeAct 范式**：脱离高层 SDK，用原生 HTTP+SSE 实现并行 Tool Calling、Pydantic 校验错误回灌自愈，并掌握基于 AST 白名单的 CodeAct 执行器何时能将多轮工具调用压缩为单轮代码执行；
3. **KV Cache 友好的上下文编译（Context Engineering）**：构建 Append-Only 静态前缀保护、超长工具输出外置句柄（Artifact Handle）与预算触发摘要压缩器，彻底避免“在 System Prompt 插动态时间戳导致 100% Prefix Cache 失效”的线上灾难；
4. **MCP 协议与独立 Tool Gateway 安全防线**：从零手写基于 stdio JSON-RPC 2.0 的 MCP Client/Server 能力协商；用独立工具网关落地风险分级、高危操作审批钩子（Human-in-the-Loop）、令牌桶限流与失败熔断器；
5. **跨会话混合检索记忆与最小 Harness 整合**：用 SQLite FTS5 词法检索 + 向量语义检索 + RRF（Reciprocal Rank Fusion）融合搭建零外部运维依赖的混合记忆库，并将全部模块装配为一个端到端可测试的最小 Agent Harness。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：完成 [`00-foundations`](../00-foundations/README.md) 左支（`python-asyncio → network-sse-rpc`），了解 HTTP/SSE 与 JSON-RPC 2.0 基础。
- **跳级自查**：若你已长期使用 LangChain/LlamaIndex/CrewAI 开发应用，强烈建议**不要跳过本阶段**——本阶段专门剥离框架黑盒，直击上下文前缀稳定性、MCP 协议帧、工具网关熔断与 RRF 混合检索等一线高频面试与生产深坑。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（100% 完整覆盖）**：全部 8 个节点的 Red→Green TDD Kata 与故障演练均在纯 CPU 离线运行（零 GPU、零强制 API Key 费用，均内置确定性 Mock LLM 与 SQLite FTS5）。
  - **可选联调**：可在完成 `minimal-harness` 后接任意本地 Ollama 或 OpenAI 兼容模型端到端实测真实多轮工具任务。

---

## 三、阶段内 DAG 拓扑（8 节点 · 3 层 · `3 → 3 → 2`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 核心闭环层 (stageOrder: 1)"]
        N1["01 · Agent 循环与状态机<br/>agent-loop-fsm"]
        N2["02 · 工具调用与结构化输出<br/>structured-tool-call"]
        N8["03 · CodeAct 代码行动范式<br/>codeact-agent-paradigm"]
        N1 --> N2
        N1 --> N8
    end

    subgraph R2["第 2 层 · 协议上下文层 (stageOrder: 2)"]
        N3["04 · 上下文编译与预算治理<br/>context-compiler"]
        N4["05 · MCP 协议与传输底层<br/>mcp-protocol"]
        N5["06 · 工具网关与权限熔断<br/>tool-gateway"]
    end

    subgraph R3["第 3 层 · 记忆整合层 (stageOrder: 3)"]
        N6["07 · 混合检索与跨会话记忆<br/>hybrid-memory"]
        N7["08 · 最小 Harness 整合<br/>minimal-harness"]
        N6 --> N7
    end

    N1 --> N3
    N2 --> N4
    N2 --> N5
    N3 --> N6
    N4 --> N7
    N5 --> N7
```

### 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 核心闭环 | 1 | [`agent-loop-fsm`](./agent-loop-fsm/index.md) | Agent 循环与状态机 | `[]` | 不依赖框架手写显式状态机 ReAct 循环，支持步数/超时/死循环熔断与流式事件回调 |
| 1 · 核心闭环 | 2 | [`structured-tool-call`](./structured-tool-call/index.md) | 工具调用与结构化输出 | `[agent-loop-fsm]` | 用原始 HTTP+SSE 跑通并行 Tool Calling 与 Pydantic 校验失败反馈自动重试 |
| 1 · 核心闭环 | 3 | [`codeact-agent-paradigm`](./codeact-agent-paradigm/index.md) | CodeAct 代码行动范式 | `[agent-loop-fsm]` | 实现基于 AST 白名单的安全 CodeAct 执行器，并对比 JSON 工具调用的轮次与 Token 节省 |
| 2 · 协议上下文 | 1 | [`context-compiler`](./context-compiler/index.md) | 上下文编译与预算治理 | `[agent-loop-fsm]` | 实现可控 Token 预算的 ContextCompiler，支持大输出外置句柄、摘要压缩并保前缀稳定 |
| 2 · 协议上下文 | 2 | [`mcp-protocol`](./mcp-protocol/index.md) | MCP 协议与传输底层 | `[structured-tool-call]` | 基于 stdio JSON-RPC 2.0 手写最小 MCP Client/Server 并跑通能力协商与工具调用 |
| 2 · 协议上下文 | 3 | [`tool-gateway`](./tool-gateway/index.md) | 工具网关与权限熔断 | `[structured-tool-call]` | 实现独立 Tool Gateway，具备风险分级、高危审批钩子、令牌桶限流与失败熔断器 |
| 3 · 记忆整合 | 1 | [`hybrid-memory`](./hybrid-memory/index.md) | 混合检索与跨会话记忆 | `[context-compiler]` | 用 SQLite FTS5 + 本地向量 + RRF 搭建混合记忆库，在 30 题自建集量化对比 Recall@5 |
| 3 · 记忆整合 | 2 | [`minimal-harness`](./minimal-harness/index.md) | 最小 Harness 整合 | `[hybrid-memory, mcp-protocol, tool-gateway]` | 整合状态机、MCP 网关、Context 编译器与记忆库，跑通完整多轮任务端到端冒烟测试 |

---

## 四、建议学习节奏（Fast-Track 速通 vs Deep-Dive 深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 速通版** | 有后端/Agent 应用开发经验，需快速补全底层工程规范 | **1–1.5 周**（每天 2 小时） | 第 1–2 天：第 1 层 3 节点（FSM / Tool Call / CodeAct）；第 3–5 天：第 2 层 3 节点（ContextCompiler / MCP / Tool Gateway，配合 MCP 报文检查器与 Context 预算模拟器）；第 6–7 天：第 3 层整合（Hybrid Memory + Minimal Harness） |
| **Deep-Dive 深潜版** | 首次系统学习 Agent Infra，计划深度源码拆解与二次扩展 | **2.5–3 周**（每天 1.5–2 小时） | 每 2 天深读 1 篇七大支柱章节，逐行精读 `learn-claude-code`、`mini-swe-agent` 与 `mcp-python-sdk` 对应源码，手写并压测全部 8 套 Kata 与 `bugs.py` 故障脚本 |

```bash
# 阶段 1 一键运行测试、参考基准与故障注入演练
python scripts/run-labs.py --stage 01-agent-infra-basics
python scripts/run-labs.py --stage 01-agent-infra-basics --mode bugs --no-record
python scripts/run-labs.py --stage 01-agent-infra-basics --mode solution --no-record
```

---

## 五、本阶段融通的标杆开源仓库与经典论文

| 来源 | 类型 | 对应节点 | 本阶段已吸收的核心机制与洞察 |
| :--- | :---: | :--- | :--- |
| **[`shareAI-lab/learn-claude-code`](https://github.com/shareAI-lab/learn-claude-code)** | 标杆教学源码 | `agent-loop-fsm`、`context-compiler`、`minimal-harness` | 从 0 到 1 渐进式复刻 nano-Claude Code：极简主循环、工具分发、上下文压缩与轨迹管理 |
| **[`SWE-agent/mini-swe-agent`](https://github.com/SWE-agent/mini-swe-agent)** | 极简工业标杆 | `minimal-harness` | ~100 行纯 Python + Bash 沙箱拿下 SWE-bench Verified >74% 的极简 Harness 设计哲学 |
| **[`modelcontextprotocol/python-sdk`](https://github.com/modelcontextprotocol/python-sdk)** & **`servers`** | 行业协议标准 | `mcp-protocol`、`tool-gateway` | `stdio` / `streamable_http` JSON-RPC 2.0 传输层、Capability 协商与工具/资源/提示原语解耦 |
| **[`openai/openai-agents-python`](https://github.com/openai/openai-agents-python)** · **[`google/adk-python`](https://github.com/google/adk-python)** · **[`huggingface/smolagents`](https://github.com/huggingface/smolagents)** | 大厂轻量 SDK | `agent-loop-fsm`、`structured-tool-call`、`codeact-agent-paradigm`、`tool-gateway` | Handoffs/Guardrails 运行时架构、事件驱动状态循环与 CodeAct 代码行动安全边界 |
| **[`letta-ai/letta`](https://github.com/letta-ai/letta)**（**MemGPT**）& **[`mem0ai/mem0`](https://github.com/mem0ai/mem0)** | 记忆系统与论文 | `context-compiler`、`hybrid-memory` | 类 OS 分层记忆（Core / Recall / Archival）与 RRF 混合召回架构 |
| **Anthropic 工程经典**（*Building Effective Agents* / *Effective Context Engineering*）& **ReAct（ICLR 2023）** & **CodeAct（ICML 2024）** | 顶会论文与权威工程文 | 全部 8 个节点 | 何时用确定性工作流 vs 自主 Agent、前缀缓存友好上下文编排、CodeAct 相比 JSON 工具调用的成功率与轮次收益 |

---

## 六、阶段结业验收标准与下游衔接

### 结业验收清单（满足全部 4 项即可进阶 Stage 2 生产级 Agent Infra）

- [ ] **8/8 TDD Kata 全绿**：`python scripts/run-labs.py --stage 01-agent-infra-basics` 全部 8 个节点 `[PASS]`，并在 `bugs.py` 中亲眼验证死循环失控、动态前缀击穿 KV 缓存、Tool Gateway 熔断失效等故障；
- [ ] **手画单机 Agent Harness 全链路架构**：能白板画出从用户输入 → `ContextCompiler` → LLM SSE 流式解析 → `ToolGateway`（分级审批/限流/熔断）→ `MCP Server` / `CodeAct` → 大输出外置句柄 → `HybridMemory` 写回的完整数据流；
- [ ] **回答 3 个高频面试深坑**：① 为什么修改早期消息或 System Prompt 里的当前时间戳会让多轮 Agent 延迟和成本暴涨数倍？② CodeAct 为什么不能只靠 `exec()` + 黑名单禁用 `__import__`（如何被属性链绕过）？③ 为什么单靠向量检索在代码标识符/报错码场景下 Recall@5 惨淡，而 BM25/FTS5 + 向量 + RRF 能显著拉升？
- [ ] **集成枢纽 Layer 2 点亮**：运行 `python projects/mini-agent-os/verify_os.py`，确认 Layer 2（核心 Harness）8/8 模块全部绿灯。

### 下游衔接

- **直通 [`02-agent-infra-advanced`](../02-agent-infra-advanced/README.md)**：将本阶段的单机 Harness 升级为具备崩溃断点续跑（Durable Execution）、多 Agent 扇出编排、A2A 互操作、MicroVM 强隔离沙箱、Browser 执行、OTel 追踪、离线回放、Eval CI 与 CaMeL 安全攻防的生产级运行时；
- **交叉衔接 [`05-capstone-and-internship`](../05-capstone-and-internship/README.md)**：`context-compiler` 直通 `agentic-prefix-kv`（推理层 Prefix KV 协同），`structured-tool-call` 直通 `constrained-decoding`（XGrammar 零重试语法约束）。
