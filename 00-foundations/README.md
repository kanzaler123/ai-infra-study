# 阶段 0C · 双轨系统底层底座（Systems & Runtime Foundations）

> **阶段定位（能力区间 `40 → 55`）**：无缝承接 [`00a-zero-foundations`](../00a-zero-foundations/README.md) 与 [`00b-llm-from-scratch`](../00b-llm-from-scratch/README.md)，把“会写 Python / PyTorch 模型”彻底升级为**高并发网络、Linux 内核隔离、CPU 缓存局部性与 PyTorch 编译执行栈**的硬核系统地基。本阶段同时作为 [`projects/mini-llm-stack/`](../projects/mini-llm-stack/README.md) 与 [`projects/mini-agent-os/`](../projects/mini-agent-os/README.md) 的共享系统底座。  
> **按需补课哲学**：不必一次性硬啃 8 个节点——进阶段 1（Agent 入门）前先通**左支**，进阶段 2（代码沙箱）前通**中支**，进阶段 3（AI Infra 入门）前通**右支**！

---

## 一、阶段学习目标与核心工程能力

完成本阶段的三条系统底座支线后，你将建立起区分“应用调包侠”与“底层 Infra 工程师”的核心系统敏感度：

1. **左支 · 异步并发与流式协议（Agent & Serving 前端必杀技）**：驾驭 Python `asyncio` 事件循环、Semaphore 并发背压、单任务超时重试与优雅取消传播；不惧 SSE 流式断连资源泄漏与 JSON-RPC 2.0 帧解析；
2. **中支 · Linux 内核、虚拟内存与容器隔离原语（沙箱 & 大模型内存治理底座）**：看懂进程信号与进程组清理、虚拟内存/Page Cache/RSS vs PSS/Pinned Memory 与 OOM Killer 机制；亲手理解 Namespace 隔离与 cgroups v2 内存/CPU/PIDs 硬限额如何挡住 Fork Bomb 与内存炸弹；
3. **右支 · 缓存局部性、PyTorch 底层与 `torch.compile` 编译栈（GPU 与算子优化入口）**：从 64B Cache Line、伪共享（False Sharing）与分块矩阵乘建立访存局部性直觉；摸清 PyTorch Tensor Stride 零拷贝视图、CUDA 异步执行队列计时陷阱、Caching Allocator 碎片，以及 TorchDynamo Graph Break → AOTAutograd → Inductor 算子融合全链路。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：
  - 左支 / 中支承接 [`00a-zero-foundations`](../00a-zero-foundations/README.md)（`python-core-eng`、`http-json-api`、`cpu-gpu-mental`）；
  - 右支承接 [`00a-zero-foundations`](../00a-zero-foundations/README.md)（`computer-bits-mem`）与 [`00b-llm-from-scratch`](../00b-llm-from-scratch/README.md)（`modern-transformer`）。
- **跳级自查**：已有后端/系统开发或 PyTorch 性能优化背景的同学，可直接按需只刷薄弱支线的 Kata 与 `§2` 生产战例。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（核心 Kata 8/8 完整覆盖）**：全部 8 个节点的 Red→Green TDD Kata 均可在纯 CPU 环境下秒级跑通，配套 Study Studio 4.0 中的 Event Loop Lag 波形仪、64B Cache Line 伪共享模拟器、MMU/TLB 与 cgroups OOM 沙盘、TorchDynamo Graph Break 融合分析器。
  - **Tier 1 · 单张 NVIDIA GPU + Linux/WSL2（推荐加餐）**：用于实测 `pytorch-internals` 异步 CUDA Event 计时偏差、用 `torch.profiler` 抓真实 GPU Trace 并在 Perfetto 中定位 Launch 空泡，以及用 Docker/`unshare` 实操 cgroups v2 OOM 退出码 `137`。

---

## 三、阶段内 DAG 拓扑（8 节点 · 3 层 · `3 → 3 → 2`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 系统并发层 (stageOrder: 1)"]
        N1["01 · Python 异步并发模型<br/>python-asyncio"]
        N2["02 · Linux 进程与虚拟内存<br/>linux-process-mem"]
        N3["03 · C++ 内存布局与缓存<br/>cpp-memory-cache"]
    end

    subgraph R2["第 2 层 · 协议隔离层 (stageOrder: 2)"]
        N4["04 · HTTP/SSE 与 RPC 协议<br/>network-sse-rpc"]
        N5["05 · 容器隔离与资源限额<br/>container-primitives"]
        N6["06 · PyTorch 底层与异步执行<br/>pytorch-internals"]
    end

    subgraph R3["第 3 层 · 剖析编译层 (stageOrder: 3)"]
        N7["07 · Profiler 与编译基础<br/>pytorch-profiler"]
        N8["08 · torch.compile 编译栈<br/>torch-compile-stack"]
    end

    N1 --> N4
    N2 --> N5
    N3 --> N6
    N6 --> N7
    N6 --> N8
```

### 节点导航

| 支线 | 层次 | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| **左支** | 1 · 系统并发 | [`python-asyncio`](./python-asyncio/index.md) | Python 异步并发模型 | `[]` | 手写带 Semaphore 限并发、单任务超时重试与优雅取消的 100 并发异步调度器 |
| **中支** | 1 · 系统并发 | [`linux-process-mem`](./linux-process-mem/index.md) | Linux 进程与虚拟内存 | `[]` | 用 `strace`/`vmstat`/`nvidia-smi` 定位进程信号、内存增长与 OOM 行为并写出诊断记录 |
| **右支** | 1 · 系统并发 | [`cpp-memory-cache`](./cpp-memory-cache/index.md) | C++ 内存布局与缓存 | `[]` | 复现矩阵行/列遍历与分块 GEMM 基准实验，结合 64B Cache Line 量化解释性能差异 |
| **左支** | 2 · 协议隔离 | [`network-sse-rpc`](./network-sse-rpc/index.md) | HTTP/SSE 与 RPC 协议 | `[python-asyncio]` | 手写支持客户端断连即取消后台任务的 SSE 流式接口与最小 JSON-RPC 2.0 帧解析器 |
| **中支** | 2 · 协议隔离 | [`container-primitives`](./container-primitives/index.md) | 容器隔离与资源限额 | `[linux-process-mem]` | 用 `unshare`/Docker 复现 PID/Net 隔离与 cgroups 内存/PIDs 限额触发并记录退出码 |
| **右支** | 2 · 协议隔离 | [`pytorch-internals`](./pytorch-internals/index.md) | PyTorch 底层与异步执行 | `[cpp-memory-cache]` | 实测同步/异步 CUDA 计时偏差，并用脚本验证 Stride 零拷贝视图与 Caching Allocator 行为 |
| **右支** | 3 · 剖析编译 | [`pytorch-profiler`](./pytorch-profiler/index.md) | Profiler 与编译基础 | `[pytorch-internals]` | 用 `torch.profiler` 抓取小模型 Trace，在 Perfetto 标出 Launch 空泡并对比 `torch.compile` 收益 |
| **右支** | 3 · 剖析编译 | [`torch-compile-stack`](./torch-compile-stack/index.md) | `torch.compile` 编译栈 | `[pytorch-internals]` | 实现 FX 图捕获/Graph Break 检测与算子融合 HBM 流量分析器，量化验证融合收益 |

---

## 四、建议学习节奏（Fast-Track 按需支线 vs Deep-Dive 全栈深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 按轨补课** | 主攻单轨（只先走 Agent 轨或 AI Infra 轨） | **4–6 天**（单支 2–3 天） | **走 Agent 轨**：先刷左支（2 天）即刻进阶段 1，待进入阶段 2 沙箱前再补中支（2 天）；**走 AI Infra 轨**：直通右支 4 节点（4 天）即刻进阶段 3 |
| **Deep-Dive 全支线深潜** | 立志成为全栈 AI × Agent Infra 工程师 | **2–3 周**（每天 1.5–2 小时） | 第 1 周：打通左支 + 中支（掌握高并发、取消传播与 Linux/容器隔离）；第 2–3 周：啃透右支 4 节点（Cache Line → PyTorch Stride/Allocator → Perfetto Trace → Dynamo/Inductor 融合） |

```bash
# 按需验证整阶段 Kata 与故障注入演练
python scripts/run-labs.py --stage 00-foundations
python scripts/run-labs.py --stage 00-foundations --mode bugs --no-record
python scripts/run-labs.py --stage 00-foundations --mode solution --no-record
```

---

## 五、三支融通主线：标杆开源仓库、课程与经典文献

| 补课支线 | 涵盖节点 | 本阶段已融通的标杆源码 / 课程 / 论文 | 重点承接下游阶段 |
| :--- | :--- | :--- | :--- |
| **左支 · 并发与协议** | `python-asyncio` → `network-sse-rpc` | `cpython/asyncio`、`anyio`、`modelcontextprotocol/python-sdk`、`temporalio/sdk-python`、`vllm`/`sglang` 异步前端与 SSE 断连取消、`httpx`/`httpcore` | 阶段 1（`agent-loop-fsm`/`structured-tool-call`/`mcp-protocol`）、阶段 2（`multi-agent-orch`）、阶段 3（`continuous-batching`/`vllm-sglang-lab`） |
| **中支 · 内核与隔离** | `linux-process-mem` → `container-primitives` | **OSTEP** / **CSAPP** / **USE Method**、`safetensors`、`OpenHands/OpenHands`、`LMCache` / `vLLM` Pinned Memory、`opencontainers/runc`、`google/gvisor`、`firecracker-microvm/firecracker`、`e2b-dev/e2b`、`opensandbox-group/OpenSandbox` | 阶段 2（`container-sandbox`/`microvm-warmpool`）、阶段 5（`agentic-prefix-kv`） |
| **右支 · 缓存与算子编译** | `cpp-memory-cache` → `pytorch-internals` → `pytorch-profiler` / `torch-compile-stack` | **CMU 10-414 Needle**、`srush/Tensor-Puzzles`、`bojieli/ai-infra-book`、`siboehm/SGEMM_CUDA`、**Stanford CS336**、**GPU MODE**、**PyTorch 2（ASPLOS 2024）**、`pytorch/pytorch`（TorchDynamo / AOTAutograd / Inductor）、`vllm`/`sglang` CUDA Graph | 阶段 3（`gpu-architecture`/`triton-kernels`/`vllm-sglang-lab`）、阶段 4（`cuda-gemm-opt`/`train-memory-zero`/`nsys-ncu-cluster`） |

---

## 六、阶段结业验收标准

满足以下对应支线的验收标准，即可顺滑进入 Agent Infra 轨（阶段 1/2）或 AI Infra 轨（阶段 3/4）：

- [ ] **全支线或目标支线 Kata 全绿**：`python scripts/run-labs.py --stage 00-foundations` 目标支线节点全部 `[PASS]`，且复现过事件循环阻塞、僵尸子进程/cgroups OOM、行/列遍历缓存抖动与 Graph Break 故障脚本；
- [ ] **左支核心问答通关**：能清晰解释 `asyncio.CancelledError` 的传播规则、为什么在协程里调用 `time.sleep` 或同步文件/CPU 计算会让所有并发 SSE 流一起卡死，以及客户端断开后如何第一时间取消后台推理请求；
- [ ] **中支核心问答通关**：能解释容器“共享宿主机内核”的安全边界、Linux `mmap` 写时复制为何在多进程加载权重时有效，以及退出码 `137`（`SIGKILL` / OOM Killer）与 `124`（超时）的排错路径；
- [ ] **右支核心问答通关**：能手算 `transpose()` 后张量 Stride 变化（为何非连续却零拷贝）、为何用 `time.perf_counter()` 裸测 CUDA 算子完全不准，以及为什么一个隐蔽的 `.item()` 同步会制造 Graph Break 并击穿 GPU 利用率。
