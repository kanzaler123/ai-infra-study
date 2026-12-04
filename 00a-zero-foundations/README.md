# 阶段 0A · 零基础工程与计算机地基（Zero-to-Infra Foundations）

> **阶段定位（能力区间 `0 → 20`）**：面向计算机底层与工程背景较薄弱、或从纯调包/业务开发转入 AI Infra × Agent Infra 的**零基础起点层**，同时构成 [`projects/mini-agent-os/`](../projects/mini-agent-os/README.md) 的 **Layer 0 工程地基**。  
> **核心理念**：不背概念，不堆术语。全部 6 个节点均采用 **DDIA 级七大支柱章节**，从 **5 分钟生活类比 + 3 大常见误区 + 15 行可跑玩具（`## 0.`）** 起步，落地到第一性原理与**纯 Python 标准库 Red→Green TDD Kata（Tier 0 CPU，零 GPU 依赖）**。

---

## 一、阶段学习目标与核心工程能力

完成本阶段后，你将彻底告别“环境一崩就抓瞎、显存全靠猜、调 SDK 不懂协议、报错只会盲目问 AI”的状态，具备以下 6 项硬工程肌肉记忆：

1. **可复现工程环境治理**：熟练使用 Shell 管道、Git 分支/回滚与 `uv` 锁文件，独立排查 `PATH`、`.env` 注入与虚拟环境冲突；
2. **现代工程化 Python 抽象**：自如运用 `dataclass`、类型标注、惰性生成器（流式省内存）、上下文管理器（资源零泄漏）与指数退避重试装饰器；
3. **二进制与大模型显存估算直觉**：亲手拆解 IEEE-754 `FP32 / BF16 / FP16` 位布局，30 秒内手算任意 7B/70B 模型权重与 KV Cache 显存，建立从 L1 Cache（1 ns）到跨机网络（ms）的数量级直觉；
4. **零 SDK 协议层掌控力**：不依赖第三方客户端库，直接解析 HTTP/1.1 报文、组装 OpenAI 兼容 JSON 请求、处理 SSE 跨包粘包拆帧与 HTTP 429/5xx 抖动退避；
5. **CPU vs GPU 与并发心智模型**：清晰区分 CPU 低延迟分支调度 vs GPU 高吞吐并行计算、PCIe 主机↔设备搬运成本，以及线程锁、线程池与子进程隔离边界；
6. **测试驱动与结构化排错**：写出密钥自动脱敏的 JSON 结构化日志、基于依赖注入的零网络单测，并能从深层 Traceback 秒级定位根因。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：**无任何硬前置**（零基础友好，只需会基本的电脑操作与最基础的编程语法）。
- **跳级自查**：若你已有 1 年以上 Python/后端工程经验，可直接运行 `python scripts/run-labs.py --stage 00a-zero-foundations` 快速体检——若 `computer-bits-mem` 与 `cpu-gpu-mental` 轻松全绿，可直接跳入 [`00b-llm-from-scratch`](../00b-llm-from-scratch/README.md) 或 [`00-foundations`](../00-foundations/README.md)。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（100% 完整覆盖）**：全部 6 个节点的 `exercise.py`、`test_correctness.py` 与 `bugs.py` 均仅依赖 Python 3.10+ 标准库，零下载、秒级跑通，也可在 [Study Studio 4.0 在线版](https://kanzaler123.github.io/ai-infra-study/) 用浏览器 **Pyodide WASM** 免安装直跑。
  - **Tier 1+ · 有 GPU 环境（可选加餐）**：可在 `cpu-gpu-mental` 顺手运行 `nvidia-smi` 对照主机内存与显存规格，并非必需。

---

## 三、阶段内 DAG 拓扑（6 节点 · 3 层 · `2 → 2 → 2`）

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

### 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 工程工具层 | 1 | [`shell-git-uv`](./shell-git-uv/index.md) | 终端、Git 与 Python 环境 | `[]` | 独立配置 `uv` 隔离环境，用 Git 完成分支提交回滚，并通过 `.env`/PATH/锁文件诊断 Kata |
| 1 · 工程工具层 | 2 | [`python-core-eng`](./python-core-eng/index.md) | Python 工程核心语法 | `[shell-git-uv]` | 用 `dataclass`、惰性生成器、上下文管理器与重试装饰器写出工程级 Python 模块并全绿通过 |
| 2 · 系统直觉层 | 1 | [`computer-bits-mem`](./computer-bits-mem/index.md) | 二进制、浮点与存储延迟 | `[python-core-eng]` | 拆解 IEEE-754 FP32/BF16 位布局，手算 7B 模型权重与 KV 显存，并建立 ns→ms 延迟直觉 |
| 2 · 系统直觉层 | 2 | [`http-json-api`](./http-json-api/index.md) | HTTP、JSON 与模型 API | `[python-core-eng]` | 不依赖第三方 SDK 解析 HTTP/1.1 报文、构造 OpenAI 请求、处理 SSE 拆包与 429 退避策略 |
| 3 · 硬件调试层 | 1 | [`cpu-gpu-mental`](./cpu-gpu-mental/index.md) | CPU vs GPU 与进程线程 | `[computer-bits-mem]` | 建立 CPU 低延迟 vs GPU 高吞吐与 PCIe 搬运心智模型，掌握线程锁、并发池与子进程隔离 |
| 3 · 硬件调试层 | 2 | [`testing-debugging`](./testing-debugging/index.md) | 单元测试、日志与排错 | `[http-json-api, cpu-gpu-mental]` | 实现密钥脱敏结构化 JSON 日志、Traceback 根因解析器与基于依赖注入的零网络单元测试 |

---

## 四、建议学习节奏（Fast-Track 速通 vs Deep-Dive 深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 速通版** | 有基本 Python/代码经验，希望快速夯实盲区 | **3–5 天**（约 10–14 小时） | Day 1：直跑 6 套 Kata 定位红灯薄弱点；Day 2–3：精读 `computer-bits-mem`、`http-json-api` 与 `cpu-gpu-mental` 的 `§2` 数学推演与战例 + 拖动 IEEE-754 模拟器；Day 4–5：补齐全部 Kata 并通过 `§7` 闭卷费曼考官 |
| **Deep-Dive 深潜版** | 纯零基础 / 转行 / 希望彻底打牢计算机地基 | **1.5–2 周**（每天 1.5–2 小时） | 第 1 周：按 `shell-git-uv → python-core-eng → computer-bits-mem → http-json-api` 逐节精读 `§0–§4`，边读边查 225+ 悬浮词典；第 2 周：攻克 `cpu-gpu-mental → testing-debugging`，逐一运行 `--mode bugs` 故障复现并完成 FSRS 首轮复习 |

### 每个节点的标准 4 步通关命令

```bash
# 1. 红灯起步：先运行 exercise 模式看到预期 [TODO] 红灯
python scripts/run-labs.py --node shell-git-uv

# 2. 先看真实故障反例，再打开 ./<node-id>/labs/exercise.py 补全实现直到全绿
python scripts/run-labs.py --node shell-git-uv --mode bugs --no-record
python scripts/run-labs.py --node shell-git-uv

# 3. 整阶段一键验收（记录个人掌握度）与参考答案基准校验
python scripts/run-labs.py --stage 00a-zero-foundations
python scripts/run-labs.py --stage 00a-zero-foundations --mode solution --no-record
python scripts/run-labs.py --stage 00a-zero-foundations --mode bugs --no-record
```

---

## 五、本阶段融通的标杆开源仓库与经典资料

| 来源 | 类型 | 对应节点 | 本阶段已吸收的核心工程洞察 |
| :--- | :---: | :--- | :--- |
| [missing-semester/missing-semester](https://github.com/missing-semester/missing-semester)（MIT Missing Semester） | 名校公开课 | `shell-git-uv`、`testing-debugging` | Shell 管道/重定向、Git 有向无环提交图原理、命令行排错与环境隔离 |
| [astral-sh/uv](https://github.com/astral-sh/uv) | 工业标杆工具 | `shell-git-uv`、`python-core-eng` | Rust 极速依赖解析、`uv.lock` 确定性复现、`uv run` 隔离执行模型 |
| [rasbt/LLMs-from-scratch](https://github.com/rasbt/LLMs-from-scratch) | 开源专著 | `python-core-eng` | 工程级模块化 Python 组织、类型安全数据流与渐进式脚手架设计 |
| [karpathy/llm.c](https://github.com/karpathy/llm.c) | 标杆源码 | `computer-bits-mem`、`cpu-gpu-mental` | 底层字节布局、FP32/BF16 精度取舍与主机↔GPU 数据搬运的硬件第一性直觉 |
| [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) & **RFC 9110 / WHATWG SSE 规范** | 协议标准与源码 | `http-json-api` | HTTP/1.1 分块传输、SSE `data:` 帧跨包重组与限流退避（`Retry-After`）语义 |
| **Jeff Dean *Numbers Every Programmer Should Know*** & **IEEE-754 标准** | 经典工程文献 | `computer-bits-mem`、`cpu-gpu-mental` | 从寄存器/L1 Cache 到 DRAM/SSD/网络的跨 6 个数量级延迟账本与浮点舍入误差分析 |

---

## 六、阶段结业验收标准与下游衔接

### 结业验收清单（满足全部 4 项即可无痛进入下一阶段）

- [ ] **6/6 TDD Kata 全绿**：`python scripts/run-labs.py --stage 00a-zero-foundations` 全部 6 个节点 `[PASS]`，且亲手运行并看懂 6 个 `bugs.py` 故障复现；
- [ ] **显存与延迟心算达标**：能不查公式，在 60 秒内口算 Llama-3-8B 在 FP32 / BF16 / INT4 下的权重体积，以及 BF16 下 4K 上下文单条请求的近似显存量级；
- [ ] **闭卷讲清 3 个核心机制**：① 为什么 BF16 比 FP16 更适合大模型训练（指数位宽防溢出）；② 为什么 SSE 流式解析不能按 TCP `recv()` 单次包直接 `json.loads`；③ 为什么 Python 多线程无法加速纯 CPU 密集型计算（GIL）却能加速并发网络 I/O；
- [ ] **集成枢纽 Layer 0 点亮**：运行 `python projects/mini-agent-os/verify_os.py`，确认 Layer 0（工程启蒙）6/6 模块全部绿灯。

### 下游衔接地图

| Stage 0A 节点 | 直接承接的下游能力 |
| :--- | :--- |
| `shell-git-uv` + `python-core-eng` | 全局所有代码实验、[`00b-llm-from-scratch`](../00b-llm-from-scratch/README.md) 从零写 Transformer、[`00-foundations/python-asyncio`](../00-foundations/python-asyncio/index.md) |
| `computer-bits-mem` | `00b-llm-from-scratch` 张量与数值稳定、[`00-foundations/cpp-memory-cache`](../00-foundations/cpp-memory-cache/index.md)、[`03-ai-infra-basics/kv-cache-phases`](../03-ai-infra-basics/kv-cache-phases/index.md)、[`04-ai-infra-advanced/quant-spec-decode`](../04-ai-infra-advanced/quant-spec-decode/index.md) |
| `http-json-api` | [`00-foundations/network-sse-rpc`](../00-foundations/network-sse-rpc/index.md)、[`01-agent-infra-basics/structured-tool-call`](../01-agent-infra-basics/structured-tool-call/index.md)、[`01-agent-infra-basics/mcp-protocol`](../01-agent-infra-basics/mcp-protocol/index.md) |
| `cpu-gpu-mental` | [`00-foundations/linux-process-mem`](../00-foundations/linux-process-mem/index.md)、[`00-foundations/pytorch-internals`](../00-foundations/pytorch-internals/index.md)、[`03-ai-infra-basics/gpu-architecture`](../03-ai-infra-basics/gpu-architecture/index.md) |
| `testing-debugging` | [`01-agent-infra-basics/minimal-harness`](../01-agent-infra-basics/minimal-harness/index.md)、[`02-agent-infra-advanced/otel-tracing`](../02-agent-infra-advanced/otel-tracing/index.md)、[`02-agent-infra-advanced/eval-harness-ci`](../02-agent-infra-advanced/eval-harness-ci/index.md) |
