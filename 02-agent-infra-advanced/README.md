# 阶段 2 · Agent Infra 进阶（Agent Infra Advanced）

> **阶段定位**：把阶段 1 的单机最小 Harness 升级为**生产级 Agent 基础设施**——攻克崩溃续跑、多 Agent 并发编排、强安全隔离沙箱、全链路可观测性、离线确定性回放与 CI 回归评测门禁。  
> **建议前置**：完成阶段 1；进入右侧沙箱分支（`container-sandbox`）前先补齐阶段 0 中支（`linux-process-mem → container-primitives`）。

## 阶段内 DAG 拓扑（10 节点 · 3 层 · `3 → 4 → 3`）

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

## 节点导航

1. [`durable-execution`](./durable-execution/index.md) — 持久化执行与断点续跑
2. [`multi-agent-orch`](./multi-agent-orch/index.md) — 多 Agent 异步编排
3. [`a2a-interop-protocol`](./a2a-interop-protocol/index.md) — A2A 跨智能体互操作
4. [`otel-tracing`](./otel-tracing/index.md) — OTel 全链路追踪体系
5. [`container-sandbox`](./container-sandbox/index.md) — 容器加固与代码沙箱
6. [`microvm-warmpool`](./microvm-warmpool/index.md) — MicroVM 沙箱与暖池
7. [`browser-computer-use`](./browser-computer-use/index.md) — 浏览器与桌面执行基建
8. [`trajectory-replay`](./trajectory-replay/index.md) — 确定性轨迹回放调试
9. [`eval-harness-ci`](./eval-harness-ci/index.md) — 自动化评测与回归门禁
10. [`agent-security-redteam`](./agent-security-redteam/index.md) — Agent 安全攻防纵深
