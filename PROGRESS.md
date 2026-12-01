# 学习进度台账（PROGRESS）

> **状态约定**（与每个节点 `index.md` 的 `status` 字段及 `GEMINI.md` 保持一致）：  
> - `todo`：未开始（前置未全完成时由校验脚本自动推导为 `locked`，前置全完成则推导为 `unlocked`）  
> - `learning`：正在攻克（建议同时不超过 2 个节点）  
> - `mastered`：已达成 `deliverable` 验收目标并通过过关自检题  
> - 运行 `node scripts/validate-workspace.mjs` 可一键校验 6 个阶段全部 43 个节点的拓扑与解锁进度。

---

## 一、全量节点进度表

### 阶段 0 · 共同基础（7 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `python-asyncio` | Python 异步并发模型 | `todo` | 否 | 阶段 1 前置 |
| `linux-process-mem` | Linux 进程与虚拟内存 | `todo` | 否 | 阶段 2.2 前置 |
| `cpp-memory-cache` | C++ 内存布局与缓存 | `todo` | 否 | 阶段 3 前置 |
| `network-sse-rpc` | HTTP/SSE 与 RPC 协议 | `todo` | 否 | 阶段 1 前置 |
| `container-primitives` | 容器隔离与资源限额 | `todo` | 否 | 阶段 2.2 前置 |
| `pytorch-internals` | PyTorch 底层与异步执行 | `todo` | 否 | 阶段 3 前置 |
| `pytorch-profiler` | Profiler 与编译基础 | `todo` | 否 | 阶段 3 前置 |

### 阶段 1 · Agent Infra 入门（7 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `agent-loop-fsm` | Agent 循环与状态机 | `todo` | 否 | |
| `structured-tool-call` | 工具调用与结构化输出 | `todo` | 否 | |
| `context-compiler` | 上下文编译与预算治理 | `todo` | 否 | |
| `mcp-protocol` | MCP 协议与传输底层 | `todo` | 否 | |
| `tool-gateway` | 工具网关与权限熔断 | `todo` | 否 | |
| `hybrid-memory` | 混合检索与跨会话记忆 | `todo` | 否 | |
| `minimal-harness` | 最小 Harness 整合 | `todo` | 否 | |

### 阶段 2 · Agent Infra 进阶（7 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `durable-execution` | 持久化执行与断点续跑 | `todo` | 否 | |
| `multi-agent-orch` | 多 Agent 异步编排 | `todo` | 否 | |
| `otel-tracing` | OTel 全链路追踪体系 | `todo` | 否 | |
| `container-sandbox` | 容器加固与代码沙箱 | `todo` | 否 | |
| `microvm-warmpool` | MicroVM 沙箱与暖池 | `todo` | 否 | |
| `trajectory-replay` | 确定性轨迹回放调试 | `todo` | 否 | |
| `eval-harness-ci` | 自动化评测与回归门禁 | `todo` | 否 | |

### 阶段 3 · AI Infra 入门（7 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `gpu-architecture` | GPU 架构与存储层次 | `todo` | 否 | |
| `roofline-arithmetic` | Roofline 与推理算术 | `todo` | 否 | |
| `kv-cache-phases` | 推理两阶段与 KV 账本 | `todo` | 否 | |
| `paged-attention` | PagedAttention 显存分页 | `todo` | 否 | |
| `triton-kernels` | Triton 算子融合入门 | `todo` | 否 | |
| `continuous-batching` | 连续批处理与引擎调度 | `todo` | 否 | |
| `vllm-sglang-lab` | 单卡推理引擎部署压测 | `todo` | 否 | |

### 阶段 4 · AI Infra 进阶（8 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `cuda-gemm-opt` | CUDA 归约与 GEMM | `todo` | 否 | |
| `train-memory-zero` | 训练显存账本与 ZeRO | `todo` | 否 | |
| `chunked-pd-serving` | 分块预填充与 PD 分离 | `todo` | 否 | |
| `flash-attention` | FlashAttention 实现 | `todo` | 否 | |
| `nccl-3d-parallel` | 集合通信与 3D 并行 | `todo` | 否 | |
| `quant-spec-decode` | 模型量化与投机解码 | `todo` | 否 | |
| `moe-cp-scaling` | MoE 专家并行与长上下文 | `todo` | 否 | |
| `nsys-ncu-cluster` | nsys/ncu 剖析与互联 | `todo` | 否 | |

### 阶段 5 · 融合项目 / 实习准备（7 节点）
| 节点 `id` | 标题 | 状态 | 已蒸馏发布 | 备注 |
| :--- | :--- | :---: | :---: | :--- |
| `agentic-prefix-kv` | Agent 前缀与 KV 协同 | `todo` | 否 | |
| `constrained-decoding` | 语法受限解码引擎 | `todo` | 否 | |
| `agentic-rl-infra` | Agentic RL 基础设施 | `todo` | 否 | |
| `capstone-build` | 端到端融合项目落地 | `todo` | 否 | |
| `infra-sys-design` | 定量速算与系统设计 | `todo` | 否 | |
| `capstone-bench` | 压测复盘与展示站蒸馏 | `todo` | 否 | |
| `coding-resume-mock` | 手撕代码与实习模拟 | `todo` | 否 | |

---

## 二、学习日志（按时间倒序追加）

### 初始化 · 六阶段 43 节点 DAG 工作台落盘
- 综合 GitHub 高星开源仓库、名校公开课与工程论文，完成 6 阶段 43 个知识节点的细粒度 DAG 拓扑编排（严格遵守展示端分层、行宽、无环与验收门禁契约）。
- 下一步：挑选第一个启动节点，开干！
