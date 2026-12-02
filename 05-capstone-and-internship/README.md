# 阶段 5 · 融合项目 / 实习准备（Capstone & Internship）

> **阶段定位**：把前面 4 个阶段积累的 **Agent Infra** 和 **AI Infra** 深度融合成高辨识度的系统能力——先啃透 3 个最具壁垒的 **A × B 黄金交叉专题**，再亲手落地并压测一个**简历级融合项目**（顺便把硬核成果蒸馏到 `kanzaler123.github.io`），最后完成 AI Infra / Agent Infra 实习面试的定向冲刺。

## 阶段内 DAG 拓扑（8 节点 · 3 层 · `3 → 3 → 2`）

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

## 节点导航

1. [`agentic-prefix-kv`](./agentic-prefix-kv/index.md) — Agent 前缀与 KV 协同
2. [`constrained-decoding`](./constrained-decoding/index.md) — 语法受限解码引擎
3. [`agentic-rl-infra`](./agentic-rl-infra/index.md) — Agentic RL 基础设施
4. [`capstone-build`](./capstone-build/index.md) — 端到端融合项目落地
5. [`infra-sys-design`](./infra-sys-design/index.md) — 定量速算与系统设计
6. [`agent-prod-flywheel`](./agent-prod-flywheel/index.md) — 生产灰度与数据飞轮
7. [`capstone-bench`](./capstone-bench/index.md) — 压测复盘与展示站蒸馏
8. [`coding-resume-mock`](./coding-resume-mock/index.md) — 手撕代码与实习模拟
