# 阶段 0B · 数学直觉与从零手写 LLM（Math Intuition & LLM from Scratch）

> **定位**：面向具备基础 Python 与计算机常识（完成 Stage 0A 或有编程经验）、尚未从底层手写过现代大语言模型的学习者。  
> **核心理念**：不背诵脱离代码的线性代数定理，也不把 `transformers.AutoModel` 当黑盒——从**矩阵乘法与交叉熵直觉**出发，亲手写一个 **100 行级 `micrograd` 自动微分引擎**、**字节级 BPE 分词器**、**带 RoPE 的因果自注意力**、**RMSNorm + SwiGLU + GQA 现代 Transformer 块**，最终在纯 CPU 上跑通**最小 LLM 训练与采样闭环**。  
> **硬件门槛**：全部 6 个节点与 Kata 实验室均为 **Tier 0（纯 CPU、零外部数据集/权重下载）**，任何笔记本电脑均可离线跑通全部红绿测试与故障演练。

## 阶段内 DAG 拓扑（6 节点 · 3 层 · `2 → 2 → 2`）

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

## 节点导航

| 层次 | 节点 ID | 中文标题 | 英文标题 | 核心交付物（红灯驱动 Kata） |
| :--- | :--- | :--- | :--- | :--- |
| **第 1 层 · 数学微梯度层** | [`linalg-prob-intuition`](./linalg-prob-intuition/index.md) | 矩阵、概率与交叉熵直觉 | Linear Algebra & Entropy | 纯 Python 实现矩阵乘、数值稳定 Softmax / Log-Softmax、交叉熵与困惑度 |
| **第 1 层 · 数学微梯度层** | [`micrograd-autograd`](./micrograd-autograd/index.md) | 手写微梯度自动微分 | Autograd from Scratch | 手写标量 `Value` DAG 自动微分引擎并通过有限差分与 PyTorch 双重梯度校验 |
| **第 2 层 · 词元注意力层** | [`bpe-tokenizer`](./bpe-tokenizer/index.md) | BPE 分词器与词表原理 | BPE Tokenizer Internals | 纯 Python 实现 UTF-8 字节级 BPE 训练与按合并优先级编码/无损解码 |
| **第 2 层 · 词元注意力层** | [`self-attention-rope`](./self-attention-rope/index.md) | 自注意力、掩码与 RoPE | Self-Attention & RoPE | 手写缩放点积因果自注意力与 RoPE 旋转位置编码，验证相对位置不变性与零未来泄露 |
| **第 3 层 · 模型闭环层** | [`modern-transformer`](./modern-transformer/index.md) | 组装现代 Transformer | Modern Transformer Block | 组装 Pre-Norm RMSNorm + SwiGLU + GQA 现代 Decoder Block 与权重共享 LM |
| **第 3 层 · 模型闭环层** | [`mini-llm-train-gen`](./mini-llm-train-gen/index.md) | 最小 LLM 训练与采样 | Mini-LLM Train & Sample | 手写 Warmup+Cosine LR、全局梯度裁剪、Temperature/Top-k/Top-p 采样与 CPU 训练闭环 |

## 五大标杆开源项目融通地图

本阶段深度吸收并横向对齐五份全球公认的 LLM 从零实现标杆资料，帮助你在同一张技术地图上看清“极简教学原型 → GPT-2 基准 → 现代 Llama/Qwen 架构 → 工业级训练工程”的完整演进：

| 标杆来源 | 核心贡献与视角 | 在本阶段对应的融合节点 | 你将吸收的关键工程洞察 |
| :--- | :--- | :--- | :--- |
| **`karpathy/micrograd`** | ~100 行标量自动微分引擎，彻底揭开 `loss.backward()` 的黑盒 | `linalg-prob-intuition`、`micrograd-autograd` | 动态计算图构建、后序 DFS 拓扑排序、多分支梯度累加（`+=` 而非 `=`）与 `zero_grad()` 铁律 |
| **`karpathy/nanoGPT`** | ~300 行极简 GPT-2 训练与推理基准，最干净的 PyTorch 训练循环范本 | `self-attention-rope`、`modern-transformer`、`mini-llm-train-gen` | 因果掩码下三角缓冲区、权重共享（Weight Tying）、参数分组 Weight Decay、Warmup + Cosine 衰减与自回归上下文裁剪 |
| **`karpathy/nanochat`** | 面向现代架构的新一代端到端极简 LLM 栈（替代 GPT-2 旧范式） | `bpe-tokenizer`、`self-attention-rope`、`modern-transformer`、`mini-llm-train-gen` | 字节级分词工程实践、无偏置 RMSNorm、RoPE 旋转编码、GQA 降 KV 显存、MuP/QK-Norm 稳定性直觉与对话采样控制 |
| **`rasbt/LLMs-from-scratch`** | 循序渐进的现代 LLM 教科书级分章实现与可视化讲解 | 全部 6 个节点 | 从词元化、Embedding、Attention 权重直觉、Pre-Norm 残差到温度缩放/Top-k 采样分布演变的渐进脚手架 |
| **`stanford-cs336/assignment1-basics`** | 斯坦福系统向 LLM 底层第一课作业规范（不调高级模块从零重写全部组件） | 全部 6 个节点 | 数值稳定 Softmax/交叉熵公式、BPE 确定性合并与字节边界安全、手动实现 RMSNorm/SwiGLU/RoPE/AdamW/梯度裁剪及单测驱动验证 |

## 统一实验验证命令

本阶段所有 6 个节点均采用**红灯驱动（TDD Kata）**与**故障注入演练（Fault Drill）**：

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

## 与上下游阶段的衔接

- **承接上游 Stage 0A（`00a-zero-foundations`）**：`linalg-prob-intuition` 跨阶段承接 `python-core-eng` 与 `computer-bits-mem`（理解浮点精度与溢出边界）；`mini-llm-train-gen` 跨阶段承接 `testing-debugging`（用确定性随机种子与单测兜底训练/采样正确性）。
- **直通下游 Stage 0C（`00-foundations`）与 Stage 3/4（AI Infra）**：当你亲手写完 RMSNorm、RoPE、GQA 与 AdamW 后，进入 `pytorch-internals`、`kv-cache-phases`、`flash-attention` 与 `train-memory-zero` 时，每一个算子融合、KV 显存账本与分布式切分策略都将变得无比透明。
