# 阶段 0A · 零基础工程与计算机地基（Zero-to-Infra Foundations）

> **定位**：面向计算机与工程背景较薄弱、或从纯调包/业务开发转入 AI Infra × Agent Infra 的**零基础起点层**。  
> **核心理念**：不背概念，不堆术语。每个节点都从 **5 分钟生活类比 + 15 行可跑玩具（`## 0.`）** 起步，再落到**第一性原理**与**红灯驱动的纯 Python 标准库 Kata（Tier 0 CPU，零 GPU 依赖）**，帮你用 1~2 周搭起通往 `00b-llm-from-scratch` 与 `00-foundations` 的坚实桥面。

---

## 阶段内 DAG 拓扑（6 节点 · 3 层 · `2 → 2 → 2`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 工程工具层 (stageOrder: 1)"]
        N1["01 · 终端、Git 与 Python 环境<br/>shell-git-uv"]
        N2["02 · Python 工程核心语法<br/>python-core-eng"]
    end

    subgraph R2["第 2 层 · 系统直觉层 (stageOrder: 2)"]
        N3["03 · 二进制、浮点与存储延迟<br/>computer-bits-mem"]
        N4["04 · HTTP、JSON 与模型 API<br/>http-json-api"]
    end

    subgraph R3["第 3 层 · 硬件调试层 (stageOrder: 3)"]
        N5["05 · CPU vs GPU 与进程线程<br/>cpu-gpu-mental"]
        N6["06 · 单元测试、日志与排错<br/>testing-debugging"]
    end

    N1 --> N2
    N2 --> N3
    N2 --> N4
    N3 --> N5
    N4 --> N6
    N5 --> N6
```

---

## 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 工程工具层 | 1 | [`shell-git-uv`](./shell-git-uv/index.md) | 终端、Git 与 Python 环境 | `[]` | 独立配置 `uv` 隔离环境，用 Git 完成分支提交回滚，并通过 `.env`/PATH/锁文件诊断 Kata |
| 1 · 工程工具层 | 2 | [`python-core-eng`](./python-core-eng/index.md) | Python 工程核心语法 | `[shell-git-uv]` | 用 `dataclass`、惰性生成器、上下文管理器与重试装饰器写出工程级 Python 模块并全绿通过 |
| 2 · 系统直觉层 | 1 | [`computer-bits-mem`](./computer-bits-mem/index.md) | 二进制、浮点与存储延迟 | `[python-core-eng]` | 拆解 IEEE-754 FP32/BF16 位布局，手算 7B 模型权重与 KV 显存，并建立 ns→ms 延迟直觉 |
| 2 · 系统直觉层 | 2 | [`http-json-api`](./http-json-api/index.md) | HTTP、JSON 与模型 API | `[python-core-eng]` | 不依赖第三方 SDK 解析 HTTP/1.1 报文、构造 OpenAI 请求、处理 SSE 拆包与 429 退避策略 |
| 3 · 硬件调试层 | 1 | [`cpu-gpu-mental`](./cpu-gpu-mental/index.md) | CPU vs GPU 与进程线程 | `[computer-bits-mem]` | 建立 CPU 低延迟 vs GPU 高吞吐与 PCIe 搬运心智模型，掌握线程锁、并发池与子进程隔离 |
| 3 · 硬件调试层 | 2 | [`testing-debugging`](./testing-debugging/index.md) | 单元测试、日志与排错 | `[http-json-api, cpu-gpu-mental]` | 实现密钥脱敏结构化 JSON 日志、Traceback 根因解析器与基于依赖注入的零网络单元测试 |

---

## 零基础学习指南（如何高效刷完 Stage 0A）

### 1. 推荐推进节奏（两条小支线，不卡顿）
1. **先打通第 1 层工具链**：`shell-git-uv` → `python-core-eng`。确保你的终端、虚拟环境、Git 版本管理和现代 Python 工程写法顺手，后续所有 Lab 都不再被环境报错打断。
2. **第 2 层双线推进**：
   - 想先摸懂大模型显存、精度与显卡原理 → 先读 `computer-bits-mem` → `cpu-gpu-mental`；
   - 想先调通大模型接口、看懂流式输出与报错码 → 先读 `http-json-api`；
3. **第 3 层收口**：在 `testing-debugging` 汇合，养成**先写测试（红灯）→ 再写实现（绿灯）→ 看结构化日志与堆栈排错**的工程师肌肉记忆。

### 2. 每个节点的标准 4 步通关法
1. **5 分钟建立直觉**：先读 `index.md` 的 `## 0.` 节，跑一遍里面的极简玩具脚本，记住“这 3 个词”。
2. **红灯起步（TDD Kata）**：运行测试命令，亲眼看到 `[TODO]` 红灯（`NotImplementedError`）：
   ```bash
   python scripts/run-labs.py --node <node-id>
   ```
3. **看反例再写实现**：先跑故障演练脚本观察真实坑点，再打开 `./<node-id>/labs/exercise.py` 补全 `# TODO(Kata)` 直到测试全绿：
   ```bash
   python scripts/run-labs.py --node <node-id> --mode bugs
   python scripts/run-labs.py --node <node-id>
   ```
4. **整阶段一键体检**：
   ```bash
   # 检查你自己的练习进度（记录 .lab-status.json）
   python scripts/run-labs.py --stage 00a-zero-foundations

   # 对照官方参考答案验证环境（不覆盖你的掌握记录）
   python scripts/run-labs.py --stage 00a-zero-foundations --mode solution --no-record

   # 一键运行本阶段全部 6 个生产故障演练
   python scripts/run-labs.py --stage 00a-zero-foundations --mode bugs
   ```

---

## 下游衔接地图（学完 Stage 0A 去哪里？）

| Stage 0A 节点 | 直接承接的下游能力 |
| :--- | :--- |
| `shell-git-uv` + `python-core-eng` | 全局所有代码实验、`00b-llm-from-scratch` 从零写 Transformer、`00-foundations/python-asyncio` |
| `computer-bits-mem` | `00b-llm-from-scratch` 张量与精度、`00-foundations/cpp-memory-cache`、`03-ai-infra-basics/kv-cache-phases`、`04-ai-infra-advanced/quant-spec-decode` |
| `http-json-api` | `00-foundations/network-sse-rpc`、`01-agent-infra-basics/structured-tool-call`、`01-agent-infra-basics/mcp-protocol` |
| `cpu-gpu-mental` | `00-foundations/linux-process-mem`、`00-foundations/pytorch-internals`、`03-ai-infra-basics/gpu-architecture` |
| `testing-debugging` | `01-agent-infra-basics/minimal-harness`、`02-agent-infra-advanced/otel-tracing`、`02-agent-infra-advanced/eval-harness-ci` |
