# 阶段 0B · 数学直觉与从零手写 LLM（Math Intuition & LLM from Scratch）

> **阶段定位（能力区间 `20 → 40`）**：面向具备基础 Python 与计算机常识（完成 [`00a-zero-foundations`](../00a-zero-foundations/README.md) 或有编程经验）、尚未从底层亲手写过现代大语言模型的学习者；本阶段直接构成 [`projects/mini-llm-stack/`](../projects/mini-llm-stack/README.md) 的 **Layer 1 模型内核**。  
> **核心理念**：不背诵脱离代码的线性代数定理，也不把 `transformers.AutoModel` 当黑盒——从**矩阵乘法与交叉熵直觉**出发，亲手写出 **100 行级 `micrograd` 自动微分引擎**、**UTF-8 字节级 BPE 分词器**、**带 RoPE 的因果自注意力**、**RMSNorm + SwiGLU + GQA 现代 Transformer Decoder**，最终在纯 CPU 上跑通**最小 LLM 训练与自回归采样闭环**。

---

## 一、阶段学习目标与核心工程能力

完成本阶段后，大模型对你而言不再是神秘的“炼丹黑盒”，而是每一维 Tensor Shape、每一次梯度反传和每一个浮点运算都尽在掌握的白盒系统：

1. **数值稳定与概率信息论直觉**：手写矩阵乘与 Log-Sum-Exp 稳定 Softmax / 交叉熵，深刻理解为何未减最大值会在 `logits > 88`（FP32）直接炸出 `NaN`；
2. **动态计算图与反向传播本质**：亲手实现支持 DAG 拓扑排序与多分支梯度累加（`+=` 而非 `=`）的标量 Autograd 引擎，彻底看懂 `loss.backward()` 与 `zero_grad()`；
3. **现代分词器工程机制**：从零训练字节级 BPE 合并表，实现按合并优先级编码与无损 UTF-8 解码，理解词表大小如何同时决定压缩率与 Embedding/LM-Head 显存开销；
4. **因果自注意力与 RoPE 数学本质**：手写缩放点积因果注意力（`1/sqrt(d_k)` 防梯度消失 + 严格上三角 `-inf` 防未来泄露）与复数旋转位置编码（RoPE），验证相对位置不变性；
5. **现代 Llama/Qwen 架构装配能力**：抛弃过时的 Post-Norm + GELU + MHA，直接按工业主流标准组装 **Pre-Norm RMSNorm + SwiGLU + GQA + Weight Tying** 解码器；
6. **端到端训练与解码采样闭环**：亲手写出 Warmup + Cosine 学习率调度、全局 L2 梯度裁剪与 Temperature / Top-k / Top-p（Nucleus）自回归采样器。

---

## 二、前置依赖与硬件档位指南

- **上游前置**：完成 [`00a-zero-foundations`](../00a-zero-foundations/README.md)（重点为 `python-core-eng`、`computer-bits-mem` 与 `testing-debugging`），或已熟练掌握 Python 与基础矩阵维度概念。
- **跳级自查**：若你已独立完成过 Stanford CS336 Assignment 1 或 `karpathy/nanoGPT` 的完整手写复现，可用 `python scripts/run-labs.py --stage 00b-llm-from-scratch` 快速验收后直接跳入 [`00-foundations`](../00-foundations/README.md) 与 [`03-ai-infra-basics`](../03-ai-infra-basics/README.md)。
- **硬件档位（详见 [`templates/lab-hardware-guide.md`](../templates/lab-hardware-guide.md)）**：
  - **Tier 0 · 纯 CPU 笔记本（100% 完整覆盖）**：全部 6 个节点的 Kata 与故障演练均**零外部数据集/零大模型权重下载**；前 3 节点仅需纯 Python，后 3 节点使用 PyTorch CPU（秒级跑完）；前 3 节点还可直接在在线版 Study Studio 4.0 的 **Pyodide WASM** 中免装运行。
  - **Tier 1 · 单张消费级 GPU（可选加餐）**：完成 `mini-llm-train-gen` 后，可将同一套模型扩大到 10M–50M 参数，在单卡上真实训练微型故事语料并直观对比 CPU vs GPU 吞吐差异。

---

## 三、阶段内 DAG 拓扑（6 节点 · 3 层 · `2 → 2 → 2`）

```mermaid
flowchart TD
    subgraph R1["第 1 层 · 数学微梯度层 (stageOrder: 1)"]
        N1["01 · 矩阵、概率与交叉熵直觉<br/>linalg-prob-intuition"]
        N2["02 · 手写微梯度自动微分<br/>micrograd-autograd"]
    end

    subgraph R2["第 2 层 · 词元注意力层 (stageOrder: 2)"]
        N3["03 · BPE 分词器与词表原理<br/>bpe-tokenizer"]
        N4["04 · 自注意力、掩码与 RoPE<br/>self-attention-rope"]
    end

    subgraph R3["第 3 层 · 模型闭环层 (stageOrder: 3)"]
        N5["05 · 组装现代 Transformer<br/>modern-transformer"]
        N6["06 · 最小 LLM 训练与采样<br/>mini-llm-train-gen"]
    end

    N1 --> N2
    N1 --> N3
    N2 --> N4
    N3 --> N4
    N4 --> N5
    N5 --> N6
```

### 节点导航

| 层次 | 节点 ID | 中文标题 | 英文标题 | 阶段内前置 (`prereqs`) | 核心交付物（红灯驱动 Kata） |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **第 1 层 · 数学微梯度层** | [`linalg-prob-intuition`](./linalg-prob-intuition/index.md) | 矩阵、概率与交叉熵直觉 | Linear Algebra & Entropy | `[]` | 纯 Python 实现矩阵乘、数值稳定 Softmax / Log-Softmax、交叉熵与困惑度 |
| **第 1 层 · 数学微梯度层** | [`micrograd-autograd`](./micrograd-autograd/index.md) | 手写微梯度自动微分 | Autograd from Scratch | `[linalg-prob-intuition]` | 手写标量 `Value` DAG 自动微分引擎并通过有限差分与 PyTorch 双重梯度校验 |
| **第 2 层 · 词元注意力层** | [`bpe-tokenizer`](./bpe-tokenizer/index.md) | BPE 分词器与词表原理 | BPE Tokenizer Internals | `[linalg-prob-intuition]` | 纯 Python 实现 UTF-8 字节级 BPE 训练与按合并优先级编码/无损解码 |
| **第 2 层 · 词元注意力层** | [`self-attention-rope`](./self-attention-rope/index.md) | 自注意力、掩码与 RoPE | Self-Attention & RoPE | `[micrograd-autograd, bpe-tokenizer]` | 手写缩放点积因果自注意力与 RoPE 旋转位置编码，验证相对位置不变性与零未来泄露 |
| **第 3 层 · 模型闭环层** | [`modern-transformer`](./modern-transformer/index.md) | 组装现代 Transformer | Modern Transformer Block | `[self-attention-rope]` | 组装 Pre-Norm RMSNorm + SwiGLU + GQA 现代 Decoder Block 与权重共享 LM |
| **第 3 层 · 模型闭环层** | [`mini-llm-train-gen`](./mini-llm-train-gen/index.md) | 最小 LLM 训练与采样 | Mini-LLM Train & Sample | `[modern-transformer]` | 手写 Warmup+Cosine LR、全局梯度裁剪、Temperature/Top-k/Top-p 采样与 CPU 训练闭环 |

---

## 四、建议学习节奏（Fast-Track 速通 vs Deep-Dive 深潜）

| 模式 | 适合人群 | 建议周期 | 推进安排 |
| :--- | :--- | :---: | :--- |
| **Fast-Track 速通版** | 会用 PyTorch 跑模型，但没手敲过底层组件 | **5–7 天**（约 15–20 小时） | Day 1–2：通关 `linalg-prob-intuition` + `micrograd-autograd` + `bpe-tokenizer`；Day 3–4：精推 `self-attention-rope`（配合 RoPE 旋转热力图模拟器）与 `modern-transformer`；Day 5–7：通关 `mini-llm-train-gen` 与全部 `bugs.py` 故障注入 |
| **Deep-Dive 深潜版** | 刚学完 0A，希望把数学与大模型内核彻底焊死 | **2–3 周**（每天 1.5–2 小时） | 每 2–3 天攻克 1 个节点：精读七大支柱章节（手推每一步数值推演）→ 玩转 Study Studio 4.0 中的 Micrograd 步进器 / Attention+RoPE 热力图模拟器 → 不看答案独立绿灯 Kata → 闭卷过 `§7` 费曼考官 |

### 统一实验验证命令

```bash
# 1. 在动手写代码前运行 exercise 模式：预期 6/6 处于 [TODO] 红灯状态
python scripts/run-labs.py --stage 00b-llm-from-scratch --mode exercise --no-record

# 2. 逐节点实现 labs/exercise.py 并验证通过（自动写入学习进度）
python scripts/run-labs.py --node linalg-prob-intuition

# 3. 校验官方参考实现（100% 绿灯基准）
python scripts/run-labs.py --stage 00b-llm-from-scratch --mode solution --no-record

# 4. 运行全部真实故障演练（亲眼观察 Softmax NaN、梯度漏清零、未来 Token 泄露等经典坑）
python scripts/run-labs.py --stage 00b-llm-from-scratch --mode bugs --no-record
```

---

## 五、本阶段融通的标杆开源仓库与经典论文

本阶段深度吸收并横向对齐五份全球公认的 LLM 从零实现标杆资料与奠基论文，帮助你在同一张技术地图上看清“极简教学原型 → GPT-2 基准 → 现代 Llama/Qwen 架构 → 工业级训练工程”的完整演进：

| 标杆来源 / 论文 | 核心贡献与视角 | 对应融合节点 | 你将吸收的关键工程洞察 |
| :--- | :--- | :--- | :--- |
| **[`karpathy/micrograd`](https://github.com/karpathy/micrograd)** | ~100 行标量自动微分引擎，揭开 `loss.backward()` 黑盒 | `linalg-prob-intuition`、`micrograd-autograd` | 动态计算图构建、后序 DFS 拓扑排序、多分支梯度累加（`+=` 而非 `=`）与 `zero_grad()` 铁律 |
| **[`karpathy/nanoGPT`](https://github.com/karpathy/nanoGPT)** | ~300 行极简 GPT-2 训练与推理基准 | `self-attention-rope`、`modern-transformer`、`mini-llm-train-gen` | 因果掩码下三角缓冲区、权重共享（Weight Tying）、参数分组 Weight Decay、Warmup + Cosine 衰减 |
| **[`karpathy/nanochat`](https://github.com/karpathy/nanochat)** | 面向现代架构的新一代端到端极简 LLM 栈 | `bpe-tokenizer`、`self-attention-rope`、`modern-transformer`、`mini-llm-train-gen` | 字节级分词工程实践、无偏置 RMSNorm、RoPE 旋转编码、GQA 降 KV 显存与对话采样控制 |
| **[`rasbt/LLMs-from-scratch`](https://github.com/rasbt/LLMs-from-scratch)** | 循序渐进的现代 LLM 教科书级分章实现 | 全部 6 个节点 | 词元化、Embedding、Attention 权重直觉、Pre-Norm 残差到温度缩放/Top-p 采样分布演变 |
| **[`stanford-cs336/assignment1-basics`](https://github.com/stanford-cs336/assignment1-basics)** | 斯坦福系统向 LLM 底层第一课作业规范 | 全部 6 个节点 | 数值稳定 Softmax/交叉熵公式、BPE 确定性合并与字节边界安全、全手写 RMSNorm/SwiGLU/RoPE/AdamW |
| **奠基论文群**（*Attention Is All You Need* / **RoFormer (RoPE)** / **GQA** / **SwiGLU** / **RMSNorm**） | 构成现代大语言模型（Llama 3 / Qwen 3 / DeepSeek）的核心积木 | `self-attention-rope`、`modern-transformer` | 理解每个现代架构演进背后的数学与系统动因（如 GQA 直接把 KV Cache 砍低 4×–8×） |

---

## 六、阶段结业验收标准与下游衔接

### 结业验收清单（满足全部 4 项即可自信进入 Stage 0C 与 AI Infra 主轨）

- [ ] **6/6 TDD Kata 全绿**：`python scripts/run-labs.py --stage 00b-llm-from-scratch` 全部 6 个节点 `[PASS]`，且验证过全部 6 个 `bugs.py` 故障演练；
- [ ] **闭卷手推三大公式与维度**：能在白板上写出 ① 数值稳定 Softmax + 交叉熵公式；② GQA 中 `Q / K / V` 与 `Output` 的精确张量形状变换；③ SwiGLU FFN 的 3 个投影矩阵参数量计算式（为何隐藏维常取 `8/3 * d_model` 对齐）；
- [ ] **排查 3 类经典模型 Bug**：能一眼识别多分支计算图梯度覆盖、Causal Mask 上三角填 `0` 而非 `-inf` 导致的未来泄露、以及 Top-p 采样中未保留概率最高 Token 导致的空分布异常；
- [ ] **集成枢纽 Layer 1 点亮**：运行 `python projects/mini-llm-stack/verify_stack.py`，确认 Layer 1（模型内核）6/6 模块全部绿灯。

### 与上下游阶段的衔接

- **承接上游 Stage 0A（[`00a-zero-foundations`](../00a-zero-foundations/README.md)）**：`linalg-prob-intuition` 跨阶段承接 `python-core-eng` 与 `computer-bits-mem`；`mini-llm-train-gen` 跨阶段承接 `testing-debugging`。
- **直通下游 Stage 0C（[`00-foundations`](../00-foundations/README.md)）与 Stage 3/4（[`03-ai-infra-basics`](../03-ai-infra-basics/README.md) / [`04-ai-infra-advanced`](../04-ai-infra-advanced/README.md)）**：当你亲手写完 RMSNorm、RoPE、GQA 与 AdamW 后，进入 `pytorch-internals`、`kv-cache-phases`、`flash-attention` 与 `train-memory-zero` 时，每一个算子融合、KV 显存账本与分布式切分策略都将彻底透明。
