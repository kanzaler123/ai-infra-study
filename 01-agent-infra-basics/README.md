# 阶段 1 · Agent Infra 入门（Agent Infra Basics）

> **阶段定位**：脱离黑盒编排框架，用纯 Python + 异步工程亲手搭起 Agent 运行时的核心底座——显式状态机、原始协议 Tool Calling、MCP 传输底层、工具安全网关、上下文编译器与混合检索记忆。  
> **建议前置**：阶段 0 左支（`python-asyncio → network-sse-rpc`）。

## 阶段内 DAG 拓扑（8 节点 · 3 层 · `3 → 3 → 2`）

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

## 节点导航

1. [`agent-loop-fsm`](./agent-loop-fsm/index.md) — Agent 循环与状态机
2. [`structured-tool-call`](./structured-tool-call/index.md) — 工具调用与结构化输出
3. [`codeact-agent-paradigm`](./codeact-agent-paradigm/index.md) — CodeAct 代码行动范式
4. [`context-compiler`](./context-compiler/index.md) — 上下文编译与预算治理
5. [`mcp-protocol`](./mcp-protocol/index.md) — MCP 协议与传输底层
6. [`tool-gateway`](./tool-gateway/index.md) — 工具网关与权限熔断
7. [`hybrid-memory`](./hybrid-memory/index.md) — 混合检索与跨会话记忆
8. [`minimal-harness`](./minimal-harness/index.md) — 最小 Harness 整合
