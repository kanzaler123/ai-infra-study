# 阶段 3 · AI Infra 入门（AI Infra Basics & Single-GPU Inference Engine）

> **阶段定位（能力区间 `55 → 70`）**：从硬件第一性原理出发，彻底吃透 GPU 执行模型、Roofline 定量算术、Python 原生 **Triton 算子融合**，并亲手拆解与复刻现代大模型推理引擎的核心三件套——**Prefill/Decode KV 账本、PagedAttention 分页显存管理、Continuous Batching 迭代级调度**，覆盖云端主力（**vLLM / SGLang**）与端侧异构卸载（**llama.cpp / GGUF**），构成 [`projects/mini-llm-stack/`](../projects/mini-llm-stack/README.md) 的 **Layer 3 单卡引擎**。

---

## 一、阶段学习目标与核心工程能力

完成本阶段后，你将告别“对着显存 OOM 盲调 `batch_size` 和 `gpu_memory_utilization`”的阶段，能用定量模型一眼看穿任何单卡推理与算子性能瓶颈：

1. **GPU 硬件架构与 Roofline 定量建模**：清晰掌握 SM、Warp（32 线程 SIMT）、寄存器/Shared Memory（SRAM）/L2/HBM 存储层次与 Tensor Core 吞吐；手推算术强度拐点 $I^*$，准确判断任意算子是 Memory-Bound 还是 Compute-Bound；
2. **Prefill vs Decode 两阶段物理规律与 KV 账本**：精确计算任意架构（MHA / GQA / MLA）的 KV Cache 字节账本，理解为何 Prefill 拼算力而 Decode 拼 HBM 带宽（以及为何 `batch=1` 时 GPU 算力利用率低至 < 2%）；
3. **PagedAttention 显存分页与前缀复用**：亲手实现带 `BlockTable`、空闲块 LRU 池、链式前缀哈希（APC）与 Copy-on-Write 的分页管理器，量化验证如何将 60%–80% 显存碎片压低至 < 4%；
4. **Triton 算子融合实战**：通关 Triton Puzzles 核心模式，理解如何通过将多次 HBM 往返融合为单次片上 SRAM 读写（Fused Softmax / RMSNorm）直接把有效带宽推近硬件峰值；
5. **Continuous Batching 与单卡引擎压测调优**：手写支持动态入队、完成即释放与显存枯竭抢占（Swap / Recomputation）的迭代级调度器；实测并发–TTFT–TPOT–吞吐曲线并分析 CUDA Graph 的 Launch 开销收益；
6. **端侧 GGUF 块量化与异构卸载**：掌握 `Q4_K` / `Q8_0` 块量化编解码、`mmap` 零拷贝内存映射与 CPU–GPU MoE 混合卸载调度策略。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：
  - 强烈建议先完成 [`00-foundations`](../00-foundations/README.md) 右支（`cpp-memory-cache → pytorch-internals → pytorch-profiler`）；
  - 熟悉现代 Transformer（GQA / RoPE / RMSNorm / SwiGLU），如尚不清晰请先补 [`00b-llm-from-scratch`](../00b-llm-from-scratch/README.md)。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（8/8 核心 Kata 完整可跑）**：全部 8 个节点的 Red→Green TDD Kata（Roofline 计算器、KV 账本、PagedBlockManager、Triton 融合 HBM 流量仿真、Continuous Batching 调度器、GGUF 块量化与卸载）均可在纯 CPU 秒级验证，并配套 Study Studio 4.0 交互模拟器与 18 类定量速算闯关！
  - **Tier 1 · 单张消费级 NVIDIA GPU（RTX 3090 / 4070 / 4090 等，12–24 GB VRAM，强烈推荐）**：用于跑真机 GPU 带宽/算力微基准、运行真 Triton Kernel、部署 vLLM/SGLang 0.5B–8B 模型做多并发压测与 CUDA Graph 对比。
  - **Tier 2 · 云端单卡 A100/H100（可选）**：按小时短租即可在更大 Batch 和长上下文下实测 FlashInfer Cascade Attention 与 vLLM V1 吞吐天花板。

---

## 三、阶段内 DAG 拓扑（8 节点 · 3 层 · `2 → 3 → 3`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 硬件建模层 (stageOrder: 1)"]
        N1["01 · GPU 架构与存储层次<br/>gpu-architecture"]
        N2["02 · Roofline 与推理算术<br/>roofline-arithmetic"]
        N1 --> N2
    end

    subgraph R2["第 2 层 · 算子缓存层 (stageOrder: 2)"]
        N3["03 · 推理两阶段与 KV 账本<br/>kv-cache-phases"]
        N4["04 · PagedAttention 显存分页<br/>paged-attention"]
        N5["05 · Triton 算子融合入门<br/>triton-kernels"]
        N3 --> N4
    end

    subgraph R3["第 3 层 · 调度引擎层 (stageOrder: 3)"]
        N6["06 · 连续批处理与引擎调度<br/>continuous-batching"]
        N7["07 · 单卡推理引擎部署压测<br/>vllm-sglang-lab"]
        N8["08 · 端侧推理与 GGUF 卸载<br/>edge-llamacpp-gguf"]
        N6 --> N7
        N6 --> N8
    end

    N2 --> N3
    N2 --> N5
    N4 --> N6
    N5 --> N7
```

### 节点导航

| 层 (`stageOrder`) | `order` | 节点 `id` | 标题 | 阶段内前置 (`prereqs`) | 验收目标 (`deliverable`) |
| :---: | :---: | :--- | :--- | :--- | :--- |
| 1 · 硬件建模 | 1 | [`gpu-architecture`](./gpu-architecture/index.md) | GPU 架构与存储层次 | `[]` | 摸清本机 GPU 的 SM/Warp/Tensor Core/HBM 规格，用微基准实测显存带宽与算力上限 |
| 1 · 硬件建模 | 2 | [`roofline-arithmetic`](./roofline-arithmetic/index.md) | Roofline 与推理算术 | `[gpu-architecture]` | 画出本机 GPU Roofline 曲线，定位 VectorAdd/LayerNorm/GEMM/MatVec 瓶颈并算清拐点 |
| 2 · 算子缓存 | 1 | [`kv-cache-phases`](./kv-cache-phases/index.md) | 推理两阶段与 KV 账本 | `[roofline-arithmetic]` | 单卡实测有无 KV Cache 的逐 Token 延迟与显存曲线，在固定模型与 `memory_allocated` 净增量口径下完成公式对账与误差归因 |
| 2 · 算子缓存 | 2 | [`paged-attention`](./paged-attention/index.md) | PagedAttention 显存分页 | `[kv-cache-phases]` | 手写带 `BlockTable` 与空闲块池的迷你分页 KV 管理器，验证碎片消除与 Copy-on-Write |
| 2 · 算子缓存 | 3 | [`triton-kernels`](./triton-kernels/index.md) | Triton 算子融合入门 | `[roofline-arithmetic]` | 通关 Triton Puzzles 核心题并单卡手写 Fused Softmax + RMSNorm，实测带宽超越 PyTorch 朴素版 |
| 3 · 调度引擎 | 1 | [`continuous-batching`](./continuous-batching/index.md) | 连续批处理与引擎调度 | `[paged-attention]` | 精读 `nano-vllm`/`mini-sglang` 调度核心并手写支持动态入队、完成释放与抢占的迭代级调度器 |
| 3 · 调度引擎 | 2 | [`vllm-sglang-lab`](./vllm-sglang-lab/index.md) | 单卡推理引擎部署压测 | `[continuous-batching, triton-kernels]` | 在单卡部署 vLLM/SGLang 跑通多并发压测，绘制并发-TTFT-TPOT-吞吐曲线并分析 CUDA Graph 收益 |
| 3 · 调度引擎 | 3 | [`edge-llamacpp-gguf`](./edge-llamacpp-gguf/index.md) | 端侧推理与 GGUF 卸载 | `[continuous-batching]` | 实现 GGUF 块量化（Q4_K/Q8_0）编解码、`mmap` 内存估算与 CPU-GPU MoE 混合卸载调度器 |

---

## 四、建议学习节奏（Fast-Track 速通 vs Deep-Dive 深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 速通版** | 有 PyTorch / 推理部署背景，希望补齐底层定量算术与源码机理 | **1.5–2 周**（每天 2 小时） | Day 1–3：`gpu-architecture` + `roofline-arithmetic` + 狂刷 Study Studio 4.0 定量速算（KV 显存 / Roofline / Decode 带宽 / Paged 碎片）；Day 4–7：`kv-cache-phases` + `paged-attention` + `triton-kernels`；Day 8–10：`continuous-batching` + `vllm-sglang-lab` + `edge-llamacpp-gguf` |
| **Deep-Dive 深潜版** | 目标系统吃透单卡推理引擎并手写工业级算子与压测报告 | **3–4 周**（每天 1.5–2 小时） | 逐节精读 8 篇七大支柱章节，同步精读 `GeeeekExplorer/nano-vllm`（~1,200 行）与 `sgl-project/mini-sglang` 核心调度文件；全部 8 套 Kata 绿灯后，在 Tier 1 单卡完成真实 Triton Benchmark 与 vLLM/SGLang 并发延迟曲线报告 |

```bash
# 阶段 3 一键验证全部 8 套 Kata、故障复现与参考实现
python scripts/run-labs.py --stage 03-ai-infra-basics
python scripts/run-labs.py --stage 03-ai-infra-basics --mode bugs --no-record
python scripts/run-labs.py --stage 03-ai-infra-basics --mode solution --no-record
```

---

## 五、本阶段融通的标杆开源仓库与顶会论文

| 来源 | 类型 | 对应节点 | 本阶段已吸收的核心机制与研究精华 |
| :--- | :---: | :--- | :--- |
| **[`GeeeekExplorer/nano-vllm`](https://github.com/GeeeekExplorer/nano-vllm)** & **[`sgl-project/mini-sglang`](https://github.com/sgl-project/mini-sglang)** | 极简教学引擎源码 | `paged-attention`、`triton-kernels`、`continuous-batching` | 千行看透 `BlockManager`（xxhash 链式哈希 + 惰性淘汰）、25 行 `store_kvcache_kernel`、Radix Tree 与 1-Step Overlap Scheduling |
| **[`vllm-project/vllm`](https://github.com/vllm-project/vllm)** & **[`sgl-project/sglang`](https://github.com/sgl-project/sglang)** | 工业级主力引擎 | `paged-attention`、`continuous-batching`、`vllm-sglang-lab` | V0→V1 统一 `KVCacheManager`、异步引擎前端、CUDA Graph 分桶录制与高并发 SLO 调优 |
| **[`flashinfer-ai/flashinfer`](https://github.com/flashinfer-ai/flashinfer)**（**MLSys 2025**） | 统一 Attention 内核 | `paged-attention`、`vllm-sglang-lab` | 统一 BSR 块稀疏布局、两阶段 `plan()/run()` KV-Split 负载均衡与 Cascade Attention |
| **[`srush/triton-puzzles`](https://github.com/srush/triton-puzzles)** · **[`linkedin/Liger-Kernel`](https://github.com/linkedin/Liger-Kernel)** · **[`gpu-mode/lectures`](https://github.com/gpu-mode/lectures)** | Triton 算子生态 | `gpu-architecture`、`triton-kernels` | Block Pointer 访存合并、片上归约融合（Fused Softmax/RMSNorm/SwiGLU）与 HBM 读写减半实战 |
| **[`ggml-org/llama.cpp`](https://github.com/ggml-org/llama.cpp)** | 端侧异构引擎标杆 | `kv-cache-phases`、`edge-llamacpp-gguf` | GGUF `Q4_K_M`/`Q8_0` 块量化、`mmap` 权重加载、Apple Silicon UMA 与 CPU-GPU MoE 混合推理 |
| **[`bojieli/ai-infra-book`](https://github.com/bojieli/ai-infra-book)** · **[`jax-ml/scaling-book`](https://github.com/jax-ml/scaling-book)** · **Stanford CS336** | 权威开源专著与公开课 | 全部 8 个节点 | 第一性定量算术模型、临界 Batch Size 推导与单卡性能边界刻画 |
| **经典奠基论文群**：**Roofline（CACM 2009）** · **Orca（OSDI 2022）** · **vLLM / PagedAttention（SOSP 2023）** · **SGLang（NeurIPS 2024）** | 顶会奠基论文 | `roofline-arithmetic`、`paged-attention`、`continuous-batching`、`vllm-sglang-lab` | 推理系统的四大基石（算术强度定界、迭代级调度、虚拟分页显存、Radix 前缀树） |

---

## 六、阶段结业验收标准与下游衔接

### 结业验收清单（满足全部 4 项即可进军 Stage 4 算子与集群扩展）

- [ ] **8/8 TDD Kata 全绿**：`python scripts/run-labs.py --stage 03-ai-infra-basics` 全部 8 个节点 `[PASS]`，且验证过全部 `bugs.py` 故障注入（如非链式前缀哈希错配、CoW 兄弟踩踏、静态批尾部拖累）；
- [ ] **定量速算全部达标**：在 Study Studio 4.0 定量速算闯关中，KV 显存上限、Roofline 拐点 $I^*$、Decode 带宽上限、Paged 内部碎片率与 Little's Law 五类题型能不查表一次算对（误差 ±5% 内）；
- [ ] **白板讲清三大单卡底层因果**：① 为什么 Decode 在小 Batch 下几乎完全受限于 HBM 带宽，直到 Batch 逼近硬件算术强度拐点 $I^*$ 才转向 Compute-Bound？② PagedAttention 的 `block_size` 选 4 vs 16 vs 128 各自的利弊与 CoW 四步流程？③ 为什么单靠 PyTorch 写 Softmax 需要 3 次 HBM 往返，而 Triton 融合算子能压到 1 次？
- [ ] **集成枢纽 Layer 3 点亮**：运行 `python projects/mini-llm-stack/verify_stack.py`，确认 Layer 3（单卡引擎）8/8 模块全部绿灯。

### 下游衔接

- **直通 [`04-ai-infra-advanced`](../04-ai-infra-advanced/README.md)**：从单卡 Triton 与基础调度跃迁至 CUDA Tiled GEMM / FlashAttention / Blackwell CuTe & FP4、ZeRO/3D/MoE 分布式训练、Chunked Prefill & PD 分离、量化与投机解码、`nsys`/`ncu` 剖析及万卡集群路由与容错；
- **交叉衔接 [`05-capstone-and-internship`](../05-capstone-and-internship/README.md)**：`paged-attention` + `vllm-sglang-lab` 直通 `agentic-prefix-kv` 与 `constrained-decoding`。
