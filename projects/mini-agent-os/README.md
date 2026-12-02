# `mini-agent-os` — 从零基础工程到生产级 Agent 运行时操作系统的集成枢纽

> **设计理念**：生产级 Agent 系统不是几句 Prompt 拼出来的，而是一台完整的 **Agent Runtime OS**——包含工程地基、异步与隔离内核、显式状态机与上下文编译器、安全沙箱与持久化执行、可观测与回归门禁，最终和底层推理引擎的 Prefix KV / 受限解码深度协同。你在 **阶段 0A → 阶段 0C → 阶段 1 → 阶段 2 → 阶段 5** 完成的每一个 Red→Green Kata，都是这台 Agent OS 的标准系统模块。

## 端到端数据流与模块拼接图

```mermaid
flowchart LR
    L0["Layer 0 · 工程启蒙 (00a)<br/>Shell/Python/HTTP/Test"] --> L1["Layer 1 · 并发与隔离内核 (00c)<br/>asyncio + SSE/RPC + Linux/Container"]
    L1 --> L2["Layer 2 · Agent Harness 核心 (01)<br/>FSM + Tool/MCP + Context + Memory"]
    L2 --> L3["Layer 3 · 生产可靠性与评测 (02)<br/>Durable WAL + Sandbox + OTel + Eval CI"]
    L3 --> L4["Layer 4 · 推理协同与压测闭环 (05)<br/>Prefix Router + XGrammar + RL + Capstone"]
```

## 五层组件映射清单（36 个核心节点）

| 层次 | 阶段目录 | 节点 `id` | 在 `mini-agent-os` 中承担的职责 |
| :--- | :--- | :--- | :--- |
| **Layer 0 · 工程启蒙** | `00a-zero-foundations` | `shell-git-uv` | 终端环境、Git 协作与 `uv` 可复现依赖隔离 |
| **Layer 0 · 工程启蒙** | `00a-zero-foundations` | `python-core-eng` | 类型标注、数据类、结构化日志与模块化工程规范 |
| **Layer 0 · 工程启蒙** | `00a-zero-foundations` | `computer-bits-mem` | 字节序、编码、浮点精度与内存边界直觉 |
| **Layer 0 · 工程启蒙** | `00a-zero-foundations` | `http-json-api` | HTTP 请求生命周期、JSON 协议与健壮 API 客户端 |
| **Layer 0 · 工程启蒙** | `00a-zero-foundations` | `cpu-gpu-mental` | CPU 串行编排 vs GPU 批量计算边界心智 |
| **Layer 0 · 工程启蒙** | `00a-zero-foundations` | `testing-debugging` | Red→Green 单测、断言契约与故障定位方法论 |
| **Layer 1 · 系统内核** | `00-foundations` | `python-asyncio` | 事件循环、Semaphore 限流、超时重试与取消传播 |
| **Layer 1 · 系统内核** | `00-foundations` | `network-sse-rpc` | SSE 流式断连取消与 JSON-RPC 2.0 帧解析 |
| **Layer 1 · 系统内核** | `00-foundations` | `linux-process-mem` | 进程信号、进程组强杀、虚拟内存与 OOM 诊断 |
| **Layer 1 · 系统内核** | `00-foundations` | `container-primitives` | Namespace 隔离与 cgroups CPU/内存/PIDs 硬限额 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `agent-loop-fsm` | 显式 ReAct 状态机与步数/超时/死循环熔断 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `structured-tool-call` | 并行 Tool Calling 与 Schema 校验失败反馈环 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `codeact-agent-paradigm` | AST 白名单安全 CodeAct 执行器与轮次/Token 优化 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `context-compiler` | Append-Only 静态前缀编译、预算治理与外置句柄 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `mcp-protocol` | 标准化 MCP Client/Server 能力协商与工具总线 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `tool-gateway` | 风险分级、高危审批钩子、令牌桶限流与熔断器 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `hybrid-memory` | FTS5 词法 + 向量检索 + RRF 跨会话混合记忆 |
| **Layer 2 · 核心 Harness** | `01-agent-infra-basics` | `minimal-harness` | 单机最小可用 Agent Harness 端到端闭环 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `durable-execution` | SQLite WAL / Checkpoint 断点续跑与幂等键去重 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `multi-agent-orch` | Supervisor-Worker 扇出扇入与单分支故障隔离 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `a2a-interop-protocol` | A2A Agent Card 发现、异步 Task 状态机与 Artifact 交换 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `otel-tracing` | OTel GenAI 全链路 Span 瀑布与 Token 成本拆解 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `container-sandbox` | 加固代码执行沙箱、防 Fork Bomb 与 Egress 防护 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `microvm-warmpool` | MicroVM 强隔离与预热暖池低延迟交付 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `browser-computer-use` | Accessibility Tree 压缩、坐标 Grounding 与浏览器会话池 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `trajectory-replay` | 离线 Mock 录制回放与零副作用根因复现 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `eval-harness-ci` | `pass@1` / `pass^k` 自动化评测与回归阻断门禁 |
| **Layer 3 · 生产运行时** | `02-agent-infra-advanced` | `agent-security-redteam` | CaMeL 数据/控制面污点隔离、Schema Pinning 与红队评测 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `agentic-prefix-kv` | 多轮工具等待期 Prefix KV TTL 保活与路由协同 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `constrained-decoding` | 推理层 JSON FSM 掩码零重试合规保障 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `agentic-rl-infra` | 沙箱 Verifier 驱动的多轮 GRPO 强化学习闭环 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `capstone-build` | 前缀路由 + Schema 守卫 + 早拒准入端到端服务 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `infra-sys-design` | 并发排队（Little's Law）与容量成本定量建模 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `agent-prod-flywheel` | 版本灰度路由、Shadow Replay、失败聚类飞轮与预算熔断 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `capstone-bench` | 端到端 A/B 消融统计与展示站蒸馏验收 |
| **Layer 4 · 融合交付** | `05-capstone-and-internship` | `coding-resume-mock` | 令牌桶、LRU 缓存与有界异步重试面试冲刺 |

## 一键校验集成状态

```bash
# 1. 快速盘点 Agent OS 全部 36 个模块的落盘与个人通关进度
python projects/mini-agent-os/verify_os.py

# 2. 对所有已落盘模块执行你的 exercise.py 端到端回归测试
python projects/mini-agent-os/verify_os.py --mode exercise

# 3. 验证所有已落盘模块的参考实现（solution.py）100% 绿灯
python projects/mini-agent-os/verify_os.py --mode solution

# 4. 运行全部故障注入演练（bugs.py）
python projects/mini-agent-os/verify_os.py --mode bugs
```
