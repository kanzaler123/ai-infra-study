# 阶段 0 · 共同基础（Foundations）

> **定位**：面向已有 `Python / PyTorch / Transformer` 基础的学习者，提供**按需补课**的系统底层地基。  
> **建议用法**：不必一次性啃完 7 个节点——进阶段 1 前先通左支，进阶段 2 沙箱前通中支，进阶段 3 前通右支。

## 阶段内 DAG 拓扑（7 节点 · 3 层 · `3 → 3 → 1`）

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
    end

    N1 --> N4
    N2 --> N5
    N3 --> N6
    N6 --> N7
```

## 节点导航

1. [`python-asyncio`](./python-asyncio/index.md) — Python 异步并发模型（阶段 1 前置）
2. [`linux-process-mem`](./linux-process-mem/index.md) — Linux 进程与虚拟内存（阶段 2/4 前置）
3. [`cpp-memory-cache`](./cpp-memory-cache/index.md) — C++ 内存布局与缓存（阶段 3 前置）
4. [`network-sse-rpc`](./network-sse-rpc/index.md) — HTTP/SSE 与 RPC 协议（阶段 1 前置）
5. [`container-primitives`](./container-primitives/index.md) — 容器隔离与资源限额（阶段 2.2 前置）
6. [`pytorch-internals`](./pytorch-internals/index.md) — PyTorch 底层与异步执行（阶段 3 前置）
7. [`pytorch-profiler`](./pytorch-profiler/index.md) — Profiler 与编译基础（阶段 3/4 前置）

## 三支融通主线与下游衔接速览

| 补课支线 | 涵盖节点 | 本阶段已融通的标杆源码 / 课程 / 规范 | 重点承接下游阶段 |
| :--- | :--- | :--- | :--- |
| **左支 · 并发与协议** | `python-asyncio` → `network-sse-rpc` | `cpython/asyncio`、`anyio`、`mcp-python-sdk`、`temporalio/sdk-python`、`vllm`/`sglang` 异步前端与 SSE 取消、`httpx`/`httpcore` | 阶段 1（`agent-loop-fsm`/`structured-tool-call`/`mcp-protocol`）、阶段 2（`multi-agent-orch`）、阶段 3（`continuous-batching`/`vllm-sglang-lab`） |
| **中支 · 内核与隔离** | `linux-process-mem` → `container-primitives` | OSTEP/CSAPP/USE、`safetensors`、`OpenHands`、`LMCache`/`vllm` Pinned Memory、`runc`、`gVisor`、`Firecracker`/`E2B`/`OpenSandbox` | 阶段 2（`container-sandbox`/`microvm-warmpool`）、阶段 5（`agentic-prefix-kv`） |
| **右支 · 缓存与算子编译** | `cpp-memory-cache` → `pytorch-internals` → `pytorch-profiler` | `CMU 10-414 Needle`、`srush/Tensor-Puzzles`、`bojieli/ai-infra-book`、`SGEMM_CUDA`、`Stanford CS336`、`GPU MODE`、PyTorch 2（ASPLOS 2024）、`vllm`/`sglang` CUDA Graph | 阶段 3（`gpu-architecture`/`triton-kernels`/`vllm-sglang-lab`）、阶段 4（`cuda-gemm-opt`/`train-memory-zero`/`nsys-ncu-cluster`） |
