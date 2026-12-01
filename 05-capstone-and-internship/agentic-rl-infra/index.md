---
id: agentic-rl-infra
title: Agentic RL 基础设施
titleEn: Agentic RL Rollout Infra
stage: 交叉专题层
stageEn: Cross-Stack Infra
stageOrder: 1
order: 3
prereqs: []
crossPrereqs: [eval-harness-ci, train-memory-zero, vllm-sglang-lab]
status: todo
deliverable: 精读 verl (HybridFlow) 架构与 3D-HybridEngine 权重重切分，单卡跑通极简多步 Rollout-更新闭环
---

# Agentic RL 基础设施

> **定位**：以 Coding / Deep Research / Tool-Use 为代表的多轮 **Agentic RL（GRPO / PPO）** 已经成为大厂 AI Infra 团队含金量最高的演进方向。它第一次把**高吞吐推理引擎（vLLM/SGLang）+ 大规模隔离沙箱集群 + 分布式训练引擎（FSDP2/Megatron）**三套异构系统拧进同一个训练步里。

## 1. 为什么必须解决它？（第一性原理与真实痛点）

与传统单轮 RLHF 不同，多轮 Agentic RL 的核心系统瓶颈不在反向传播，而在**异构阶段耦合与长尾 Rollout**：

1. **Rollout + Sandbox 吃掉 70%~85% 墙钟时间**：单条轨迹往往包含 5~20 轮模型生成与代码执行，GPU 训练只占极小比例，大部分时间在等解码与沙箱单测返回。
2. **长尾木桶效应（Straggler Rollouts）**：同批 64 条并发轨迹中，63 条在 6 秒内结束，第 64 条陷入死循环或编译大项目耗时 60 秒——在同步 RL 里，全集群其余 GPU 只能原地空等 54 秒！
3. **训推并行切分失配与权重同步 OOM**：训练引擎为了省显存采用 FSDP / ZeRO-3 / Megatron 3D 并行，而 Rollout 引擎为了低延迟采用纯 Tensor Parallel（vLLM/SGLang）。如果朴素落盘再加载，或同卡保留两份权重副本，立刻触发 OOM 与巨额同步停顿。
4. **多轮轨迹梯度污染**：把环境/工具返回的 `Observation`（报错堆栈、网页正文、测试输出）错算进策略梯度，模型会开始“努力拟合报错文本”，直接练废！

```mermaid
flowchart LR
    A["Single-Controller (verl / Ray 调度器)"] --> B["Rollout 引擎 (vLLM / SGLang 多轮解码)"]
    B <-->|"并发 Tool Call / Stdout"| C["高并发安全沙箱池 (Warm Pool + 超时截断)"]
    B -->|"完整轨迹 + 严格 loss_mask"| D["Verifier / 规则奖励 + 组内优势计算 (GRPO)"]
    D --> E["Actor 训练引擎 (FSDP2 / Megatron 反向更新)"]
    E -->|"3D-HybridEngine 就地重切分 / NCCL 广播"| B
```

> **前置基础速览（强化学习最小直觉）**：如果你之前只做过预训练或 SFT，用 3 句话建立 LLM RL 心智即可顺畅读懂本节——
> 1. **策略（Policy $\pi_\theta$）与轨迹（Trajectory / Rollout）**：语言模型本身就是策略 $\pi_\theta(a_t \mid s_t)$，每生成一个 Token 是一步动作，整段推理与工具调用历史构成一条轨迹；
> 2. **奖励（Reward $r$）与优势（Advantage $\hat{A}$）**：SFT 只会模仿标准答案，而 RL 用外部 Verifier（如代码单测通过 = +1、失败 = 0）给整条轨迹打分；**优势 $\hat{A}$** 衡量“这条轨迹比同题平均表现好多少”，正优势放大生成概率，负优势抑制生成概率；
> 3. **PPO Clip vs GRPO**：为防止一次更新步子太大把模型训崩，PPO 引入旧策略概率比 $\rho_t = \pi_\theta / \pi_{\text{old}}$ 裁剪区间 $[1-\epsilon, 1+\epsilon]$，并额外训练一个 Critic 网络估计基线；**GRPO** 则对同一题并行采样 $G$ 条轨迹，直接用组内均值/标准差当基线，省掉整套 Critic 网络。

## 2. 核心原理深挖

### 2.1 GRPO vs PPO 的系统账本

经典 PPO 需要同时驻留 4 个大组件：**Actor（可训练）+ Critic（可训练）+ Reference（冻结）+ Reward Model（冻结）**，显存与通信开销巨大。面向可验证任务（代码单测、数学求解、工具正确性）的 **GRPO（Group Relative Policy Optimization）** 在系统层做了一次大瘦身：

- 对同一 Prompt $q$ 采样一组 $G$ 条轨迹 $\{o_1, \dots, o_G\}$，由确定性沙箱/规则 Verifier 给出标量奖励 $r_i$；
- 直接用组内标准化奖励作为优势估计，彻底删掉 Critic 与 Reward Model（集群显存直降 **~40%~50%**）：
  $$\hat{A}_i = \frac{r_i - \text{mean}(\{r_1, \dots, r_G\})}{\text{std}(\{r_1, \dots, r_G\}) + \varepsilon}$$
- 目标函数仅对 **Assistant 生成且 `loss_mask = 1` 的 Token** 计算裁剪代理目标与参考策略 KL 惩罚：
  $$\mathcal{L}_{\text{GRPO}}(\theta) = -\frac{1}{\sum_{i,t} m_{i,t}} \sum_{i=1}^{G} \sum_{t} m_{i,t} \left[ \min\big(\rho_{i,t}\hat{A}_i,\; \text{clip}(\rho_{i,t}, 1-\epsilon, 1+\epsilon)\hat{A}_i\big) - \beta D_{\text{KL}}(\pi_\theta \,\|\, \pi_{\text{ref}}) \right]$$
  其中 $\rho_{i,t} = \frac{\pi_\theta(a_{i,t}\mid s_{i,t})}{\pi_{\text{old}}(a_{i,t}\mid s_{i,t})}$，且所有可训练状态只剩 Actor 一份（Ref 权重可按需 offload 或与 LoRA 基座共享）。

### 2.2 Colocated（verl 3D-HybridEngine）vs Disaggregated Async 架构

| 维度 | Colocated 共卡分时（`verl` 3D-HybridEngine） | Disaggregated 训推分离异步（`OpenRLHF` / `SkyRL`） |
| :--- | :--- | :--- |
| **硬件拓扑** | 同一组 GPU 交替跑 Rollout 与 Train | 独立 Rollout 卡池 + 独立 Training 卡池并行流水 |
| **权重同步** | **micro-DP 组内 AllGather 就地重切分**，无跨机落盘、零冗余副本，秒级切换 | NCCL Broadcast / RDMA 跨卡池推送最新权重（参数版本号递增） |
| **GPU 气泡** | 受组内最长尾轨迹拖累，存在阶段切换气泡 | 连续生产消费轨迹队列，彻底消除长尾同步等待气泡 |
| **算法语义** | 严格 **On-Policy**（$\pi_{\text{old}}$ 与当前权重零滞后），收敛最稳 | 存在可控 **Off-Policy 滞后（Staleness）**，需限制最大版本差 $\Delta v \le k$ 并辅以 IS 裁剪 |
| **适用规模** | 单卡 ~ 128 卡、追求极致显存利用率与稳定收敛 | 千卡集群、超长多轮 Coding/Search Agent（轨迹长度方差极大） |

**verl（HybridFlow, EuroSys '25）核心设计亮点**：将全局数据流编排（Single-Controller，用几十行 Python 描述谁先跑、谁后跑）与底层分布式计算（Multi-Controller，各自内部走 SPMD 通信）解耦；并在 Actor 结束梯度更新后，卸载优化器状态、通过 **3D-HybridEngine** 把训练切分就地重排成 vLLM/SGLang 所需的 TP 布局，把切换耗时从分钟级压到秒级。

### 2.3 长尾轨迹（Straggler）与沙箱背压治理

解决多轮 Agentic RL 长尾必须“推理侧 + 沙箱侧”联动：
1. **Partial Rollout（跨步续跑）**：单步设软时间预算，到点未跑完的少数长尾轨迹不强杀也不死等，保留其当前上下文进入下一轮权重继续滚完（标记混合策略版本）。
2. **Oversampling + Early Cutoff**：计划收集 64 组轨迹，实际并发发 80 组，前 64 组完成即刻送入训练，剩余极慢尾部取消或降级回收。
3. **沙箱暖池 + 令牌桶背压**：上千并发 Rollout 齐发 `pytest` 时，最先崩的往往不是 GPU 而是宿主机进程表、内核 cgroup 或磁盘 I/O；必须用阶段 2.2 的预热容器池、单任务硬超时（如 15 s）与全局并发上限做背压保护。

### 2.4 多轮轨迹的严格 `loss_mask` 契约

在多轮对话拼接序列中，每一段 Token 的掩码规则必须做到 **零错位（Off-by-one 必查）**：

| 轨迹区段 | 示例内容 | `loss_mask` | 原因说明 |
| :--- | :--- | :---: | :--- |
| `System + User Prompt` | 任务说明与初始代码库 | `0` | 外部输入，非策略动作 |
| `Turn 1 Assistant` | `<think>...</think><tool_call>...</tool_call>` | `1` | 策略产生的动作 Token，参与梯度更新 |
| `Turn 1 Observation` | `<tool_response>AssertionError...</tool_response>` | **`0`** | **环境返回，严禁求梯度！** |
| `Turn 2 Assistant` | `<think>修复边界...</think><final>42</final>` | `1` | 策略修正动作，接收最终奖励信用分配 |
| `Padding Tokens` | Batch 右填充对齐区 | `0` | 无效占位符 |

**漏掩码 Observation 的灾难后果**：正向奖励轨迹里的报错文本和工具输出会被强化（模型学会在回答里伪造 `<tool_response>` 幻觉），负向奖励轨迹里正确的环境输出会被惩罚，KL 散度迅速发散！

## 3. 工程实战与最小可运行代码

以下单卡 PyTorch 脚本完整跑通一个最小多轮 **Agentic GRPO 闭环**：内置确定性 Python 表达式工具环境、精确构造多轮 `loss_mask`（含断言检查 Observation 区域全为 0）、计算组内相对优势与裁剪 GRPO Loss，零外部下载即可在单卡或 CPU 3 秒跑通验证。

```python
"""单卡极简多轮 Agentic GRPO 闭环（严格 Observation loss_mask 验证）。"""
import re
import torch
import torch.nn as nn
import torch.nn.functional as F

VOCAB = ["<pad>", "<bos>", "<eos>", "Q:", "CALL:", "OBS:", "ANS:", "+", "-", "0", "1", "2", "3", "4", "5", "6", "7", "8", "9"]
STOI = {s: i for i, s in enumerate(VOCAB)}
ITOS = {i: s for i, s in enumerate(VOCAB)}


class TinyPolicyLM(nn.Module):
    def __init__(self, vocab_size: int = len(VOCAB), d_model: int = 64) -> None:
        super().__init__()
        self.emb = nn.Embedding(vocab_size, d_model)
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.proj = nn.Linear(d_model, d_model)
        self.ffn = nn.Sequential(nn.LayerNorm(d_model), nn.Linear(d_model, 128), nn.GELU(), nn.Linear(128, d_model))
        self.head = nn.Linear(d_model, vocab_size)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        x = self.emb(ids)
        b, t, d = x.shape
        q, k, v = self.qkv(x).chunk(3, dim=-1)
        scores = (q @ k.transpose(-2, -1)) * (d**-0.5)
        causal = torch.triu(torch.ones(t, t, device=ids.device, dtype=torch.bool), diagonal=1)
        attn = F.softmax(scores.masked_fill(causal, float("-inf")), dim=-1) @ v
        x = x + self.proj(attn)
        return self.head(x + self.ffn(x))


def sandbox_calc(expr: str) -> str:
    """确定性工具沙箱：仅允许简单加减法并返回结果字符串。"""
    if not re.fullmatch(r"[0-9][+-][0-9]", expr):
        return "0"
    return str(eval(expr))  # 受严格正则白名单约束


@torch.no_grad()
def rollout_multi_turn(model: TinyPolicyLM, a: int, b: int, device: torch.device) -> tuple[list[int], list[int], float]:
    """执行 2 轮轨迹: Prompt -> Assistant(CALL) -> Sandbox(OBS, mask=0) -> Assistant(ANS)."""
    tokens = [STOI["<bos>"], STOI["Q:"], STOI[str(a)], STOI["+"], STOI[str(b)]]
    mask = [0] * len(tokens)  # Prompt 不算 Loss

    def sample_n(n: int) -> list[int]:
        gen: list[int] = []
        for _ in range(n):
            logits = model(torch.tensor([tokens], device=device))[0, -1]
            tid = int(torch.distributions.Categorical(logits=logits).sample())
            tokens.append(tid)
            mask.append(1)  # 仅 Assistant 生成位为 1
            gen.append(tid)
        return gen

    # Turn 1: Assistant 发出工具调用，格式期待 CALL: a + b
    call_ids = sample_n(4)
    call_str = "".join(ITOS[i] for i in call_ids).replace("CALL:", "")
    # Environment Observation: 严格置 loss_mask = 0
    obs_val = sandbox_calc(call_str)
    obs_ids = [STOI["OBS:"]] + [STOI[c] for c in obs_val if c in STOI]
    tokens.extend(obs_ids)
    mask.extend([0] * len(obs_ids))
    obs_slice = slice(len(tokens) - len(obs_ids), len(tokens))
    assert all(m == 0 for m in mask[obs_slice]), "FATAL: Observation token leaked into loss_mask!"

    # Turn 2: Assistant 结合 Observation 输出最终答案
    ans_ids = sample_n(2)
    ans_str = "".join(ITOS[i] for i in ans_ids)
    expected = str(a + b)
    reward = 1.0 if ans_str == f"ANS:{expected}" else (0.3 if obs_val == expected else 0.0)
    return tokens, mask, reward


def seq_logprobs(model: TinyPolicyLM, ids: torch.Tensor) -> torch.Tensor:
    logits = model(ids[:, :-1])
    logp = F.log_softmax(logits, dim=-1)
    return logp.gather(-1, ids[:, 1:].unsqueeze(-1)).squeeze(-1)


def train_toy_grpo(steps: int = 12, group_size: int = 4) -> None:
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    policy = TinyPolicyLM().to(device)
    ref = TinyPolicyLM().to(device)
    ref.load_state_dict(policy.state_dict())
    opt = torch.optim.AdamW(policy.parameters(), lr=3e-3)

    for step in range(steps):
        trajs = [rollout_multi_turn(policy, 3, 4, device) for _ in range(group_size)]
        rewards = torch.tensor([r for _, _, r in trajs], device=device)
        adv = (rewards - rewards.mean()) / (rewards.std() + 1e-6)
        max_len = max(len(t) for t, _, _ in trajs)
        pad_ids = torch.zeros((group_size, max_len), dtype=torch.long, device=device)
        pad_mask = torch.zeros((group_size, max_len), dtype=torch.float32, device=device)
        for i, (tok, m, _) in enumerate(trajs):
            pad_ids[i, :len(tok)] = torch.tensor(tok, device=device)
            pad_mask[i, :len(m)] = torch.tensor(m, dtype=torch.float32, device=device)

        shift_mask = pad_mask[:, 1:]  # 对齐 next-token 预测位置
        with torch.no_grad():
            old_lp = seq_logprobs(policy, pad_ids)
            ref_lp = seq_logprobs(ref, pad_ids)

        for _ in range(2):  # 2 个 PPO/GRPO inner epochs
            new_lp = seq_logprobs(policy, pad_ids)
            ratio = torch.exp(new_lp - old_lp)
            surr = torch.minimum(ratio * adv.unsqueeze(1), torch.clamp(ratio, 0.8, 1.2) * adv.unsqueeze(1))
            kl = torch.exp(ref_lp - new_lp) - (ref_lp - new_lp) - 1.0  # Schulman 非负 KL 近似
            loss = -((surr - 0.02 * kl) * shift_mask).sum() / shift_mask.sum().clamp_min(1.0)
            opt.zero_grad()
            loss.backward()
            opt.step()

        if step % 4 == 0 or step == steps - 1:
            mem_mb = torch.cuda.max_memory_allocated() / 1e6 if device.type == "cuda" else 0.0
            print(f"step={step:02d} | mean_reward={rewards.mean():.3f} | loss={loss.item():.4f} | peak_vram={mem_mb:.1f}MB")


if __name__ == "__main__":
    train_toy_grpo()
```

## 4. 融通精讲：开源书 × 公开课 × 标杆源码 × 论文合流

### 4.1 多源知识融通（统一视角与关键洞察）

将 **DeepSeek-R1（GRPO）**、**HybridFlow / verl**、**AReaL** 以及 **OpenRLHF / Agent-R1** 四套标杆体系贯通起来看，现代多轮 Agentic RL 基础设施的设计围绕**四个正交的系统轴**展开：

1. **算法瘦身轴（DeepSeek-R1 / GRPO）**：经典 PPO 需要同驻 Actor + Critic + Reference + Reward 四个大模型，显存与同步成本高昂；GRPO 用组内 $G$ 条轨迹的相对归一化优势 $\hat{A}_i$ 与确定性规则/沙箱单测奖励彻底移除 Critic 与学习型 Reward Model，将静态显存直降 **40%–50%**，但也将系统的头号瓶颈彻底转移到了 **长上下文大组 Rollout 解码与高并发沙箱 I/O**。
2. **控制面与权重重排轴（HybridFlow / verl）**：RLHF/GRPO 既有灵活多变的宏观算法控制流（谁先算、算几次、何时同步），又有底层极端重度的分布式矩阵通信。`verl` 采用 **Single-Controller（集中编排数据流）+ Multi-Controller（SPMD 分布式执行）** 混合编程模型，并用 **3D-HybridEngine** 解决“训练态 3D/FSDP2 切分”与“推理态 vLLM/SGLang TP 切分”之间的零冗余高速重排，将权重切换停顿从分钟级压到秒级。
3. **同步气泡消除轴（AReaL 全异步解耦）**：在长思维链推理与多轮 Coding Agent 场景中，同一 Batch 内轨迹长度呈重尾分布（90% 短轨迹在数秒结束，10% 超长编码调试耗时 10× 以上）。同步 RL 中 90% 的 GPU 被迫干等最后 1 条 Straggler 轨迹。**AReaL** 彻底解耦 Rollout 生成池与 Trainer 训练池，引入**可中断生成（Interruptible Generation）**与**陈旧度感知（Staleness-Aware）解耦 PPO/GRPO 裁剪**，把同步等待气泡转化为全集群持续高吞吐流水线。
4. **多轮环境交互与梯度纯洁性轴（OpenRLHF & Agent-R1）**：单轮 RL 只需区分 Prompt 与 Response，而多轮工具 Agent 轨迹交替穿插 `Assistant Action` 与 `Tool Observation`。`OpenRLHF` 与 `Agent-R1` 将 Ray 异步环境交互与严格的 **Observation Loss Masking**（工具返回位一律置 `0`，并严格对齐 Next-Token 移位）作为系统级硬不变量，杜绝策略梯度拟合外部 Shell 报错文本或伪造 `<tool_response>` 幻觉。

#### 四大 Agentic RL 基础设施架构全景对比

| 系统 / 框架 | 代表论文与年份 | 硬件布局模式 | 权重同步核心机制 | 长尾 Straggler 治理手段 | 多轮工具与 `loss_mask` 契约 | 最优适用规模与边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`volcengine/verl`** | *HybridFlow*（EuroSys '25） | 默认 **Colocated 共卡分时**（亦支持分离配置） | **3D-HybridEngine**：卸载优化器 + micro-DP 组内 AllGather 就地重切分至 vLLM/SGLang | 支持异步 Agent Loop、Partial Rollout 扩展；纯同步步内仍受最长尾影响 | 完整多轮 Tool Agent Loop，Token 级 `response_mask` 严格屏蔽外部 Observation | 单机 8 卡 ~ 数百卡；追求极致显存复用与严格 On-Policy 稳定收敛 |
| **`inclusionAI/AReaL`** | *AReaL*（NeurIPS '25） | **完全 Disaggregated 全异步**（独立生成池 + 训练池） | 版本化参数异步广播 + 推理引擎**可中断就地热更**续跑 | **根治长尾**：无全局同步屏障，连续生产消费 Rollout Buffer + 并发限流控陈旧度 | 轨迹片段记录各自行为策略版本号与 `log_prob`，天然适配超长多轮推理/代码 | 百卡 ~ 千卡大集群；轨迹长度方差极大的深度推理与 Coding Agent |
| **`OpenRLHF/OpenRLHF`** | 工业级模块化开源标杆 | **Ray 异构卡池分离**（Actor / Ref / vLLM 独立 PlacementGroup） | 跨卡池 **NCCL Broadcast** 直接推权重到 vLLM（零落盘） | 异步 vLLM Rollout Engine + Ray 并发多轮环境回调 | 模块化 `ExperienceMaker` 支持自定义多轮工具环境与 Action Mask | 中大规模快速实验迭代，架构清晰易二次定制 |
| **`AgentR1/Agent-R1`** | 基于 `verl` + DeepSeek-R1 范式 | 复用 `verl` 底座扩展多轮环境调度 | 继承 `verl` 权重重切分通路 | 沙箱单步硬超时截断 + 多轮最大步数上限 | 明确定义 `ToolEnv` 协议与 **Step-level Observation Loss Masking**（含过程/终态奖励接口） | 单卡 ~ 多机多轮搜索/代码 Tool-Use Agentic RL 入门与复现首选 |

### 4.2 标杆源码深度拆解（模块路径、核心机制与工程取舍）

#### 1) `volcengine/verl`（HybridFlow）：混合控制器与 3D-HybridEngine 就地重切分

精读 `verl` 源码务必盯住“控制流分派”与“显存切换瞬间”两条主线：

- **Single-Controller 数据流编排（`verl/trainer/ppo/ray_trainer.py` & `verl/single_controller/ray/base.py`）**：
  - `RayPPOTrainer.fit()` 用极其精炼的集中式 Python 循环描述完整 RL 步进：`actor_rollout_wg.generate_sequences(batch)` → `compute_ref_log_prob` → `compute_advantage`（支持 GRPO / GAE / RLOO 无缝切换）→ `actor_rollout_wg.update_actor(batch)`。
  - 底层通过 `@register(dispatch_mode=Dispatch.DP_COMPUTE_PROTO)` 装饰器把中心控制器上的 `DataProto` 切片按数据并行维度分发给 `RayWorkerGroup`，各 Worker 内部仍以纯 SPMD（FSDP2 / Megatron）跑原生 NCCL 集合通信——既保留了单进程写算法的简洁性，又不引入中心节点数据面瓶颈。
- **3D-HybridEngine 零冗余重切分（`verl/workers/sharding_manager/fsdp_vllm.py` & `megatron_vllm.py`）**：
  - 核心在于 Python 上下文管理器 `with self.sharding_manager:` 的 `__enter__` / `__exit__` 生命周期：
    1. **进入 Rollout 前（`__enter__`）**：将训练态优化器状态与梯度卸载至 CPU 内存释放 HBM；仅在包含目标推理 TP 组的 **micro-DP 局部子组**内执行 `AllGather` 收集 FSDP2/Megatron 分片权重，逐层直接喂给同卡 vLLM/SGLang 引擎的 `load_weights()`，并唤醒推理 KV Cache（`wake_up`）。整个过程**不落盘、不维护双份常驻全量权重副本**。
    2. **退出 Rollout 后（`__exit__`）**：立刻挂起并释放 vLLM KV Cache 与临时推理权重视图（`sleep`），换回训练态分片与优化器进入 Actor 反向传播。
  - **关键工程取舍**：`verl` 把切换耗时压到数秒且保持严格 On-Policy（$\pi_{\text{old}} = \pi_\theta$ 零版本滞后），但显存峰值恰恰出现在 `AllGather` 正在装填推理权重的过渡窗口，必须靠逐层/分桶（bucketed）重切分与 `gpu_memory_utilization` 余量控制防止瞬间 OOM。

#### 2) `inclusionAI/AReaL`：全异步解耦、可中断生成与陈旧度门控

- **系统拓扑解耦**：集群显式划分为 **Generation Workers**（运行 SGLang/vLLM 持续从 Prompt 队列拉题解码）与 **Training Workers**（运行 FSDP/Megatron 持续从 Rollout Buffer 消费满批轨迹更新参数），中间由轻量 **Controller & Weight Sync Service** 协调版本演进。
- **可中断生成（Interruptible Generation）**：这是解决超长轨迹（如 32K 思考链或多轮调试）与权重热更新冲突的精髓。当 Trainer 产出新版本权重 $\theta^{(v+1)}$ 时，传统系统必须停接新请求并干等所有在途长请求跑完（Drain Bubble）；AReaL 允许直接中断正在生成的长轨迹，将其已生成的 Token 序列与对应阶段的行为策略 `log_prob` 暂存，秒级完成推理引擎权重热更新后，再带着已有前缀续跑剩余部分（同一条轨迹允许跨版本分段生成，每段精确绑定其采样时的行为分布）。
- **解耦 PPO/GRPO 与陈旧度控制（Staleness Control）**：
  - 全异步意味着 Trainer 消费到的轨迹可能来自 $\Delta v$ 步之前的旧权重 $\pi_{\text{behav}}$。若放任 $\Delta v$ 无界增长，重要性采样比 $\rho_t = \pi_\theta / \pi_{\text{behav}}$ 方差爆炸会导致训练崩塌。
  - AReaL 一方面在系统层通过**在途请求并发配额**硬限制平均版本滞后不超过阈值 $\eta$；另一方面在目标函数中解耦近端策略（Proximal Policy，由当前最新权重或刚更新窗口提供稳定锚点）与行为策略（Behavior Policy，用于重要性修正与裁剪），在消除同步气泡的同时稳住收敛精度。
- **关键工程取舍**：生成池与训练池的卡数配比必须随任务平均生成长度动态平衡——若训练池过快消费完 Buffer 会撞上陈旧度下限空等，若生成池过快则积压大量超龄废弃轨迹。

#### 3) `OpenRLHF/OpenRLHF` 与 `AgentR1/Agent-R1`：Ray 异构卡池与多轮 Observation Masking

- **`OpenRLHF`（`openrlhf/trainer/ray/ppo_actor.py`、`vllm_engine.py`、`experience_maker.py`）**：利用 Ray Placement Group 清晰隔离 Actor 训练卡组与 vLLM 推理卡组，训练步结束后经 **NCCL Broadcast** 直接把 Actor 参数推送至远端 vLLM Engine 显存（无磁盘中转），代码模块化程度极高，便于直观对照“分离卡池 NCCL 广播”与 `verl` “共卡 `3D-HybridEngine` 就地重排”的底层差异。
- **`Agent-R1` 多轮工具轨迹封装**：在多轮 Rollout 中显式抽象 `BaseToolEnv.step(action) -> (obs, reward, done)`，每次交互都将 `Assistant` 生成 Token 追加至序列并记 `action_mask = 1`，将沙箱/工具返回的 `Observation` Token 经 Chat Template 编码追加并强制记 **`action_mask = 0`**。在计算 GRPO 损失时严格执行 `shift_mask = action_mask[:, 1:]` 与 `logprobs[:, :-1]` 对齐，并校验 `shift_mask` 中所有环境位恒为 `0`——防止正奖励轨迹诱发模型“自己编造 `<tool_response>`”以及负奖励轨迹破坏语言先验。

### 4.3 核心论文精要与复现桥梁

1. **HybridFlow / verl（EuroSys 2025）— *HybridFlow: A Flexible and Efficient RLHF Framework***（Sheng et al.）
   - **核心问题**：既有 RLHF 框架要么采用纯单控制器导致底层大规模通信低效，要么采用纯多控制器把控制流硬编码进分布式通信代码难以扩展新算法，且训推权重布局失配带来巨额重切分开销。
   - **核心机制**：提出 **Single-Controller + Multi-Controller 混合编程模型**，以及支持微数据并行组内就地重排的 **3D-HybridEngine**，消除训练态（3D/FSDP）与生成态（TP）切换时的冗余显存与跨机拷贝。
   - **定量洞察与单卡复现桥梁**：在各类 RLHF/GRPO 负载上实现 **1.53×–20.57×** 端到端吞吐提升，权重重切分耗时最高降低约 **89%**。按本节点 Lab 1 精读 `ray_trainer.py` 与 `fsdp_vllm.py` 绘制完整显存峰值与切换时序图，即可彻底掌握共卡训推的工程本质。
2. **AReaL（NeurIPS 2025）— *AReaL: A Large-Scale Asynchronous Reinforcement Learning System for Language Reasoning***（`inclusionAI/AReaL`）
   - **核心问题**：面向长思维链推理与多轮 Coding 的同步 RL 被长尾轨迹严重拖垮，单步内大部分 GPU 在同步屏障前空转等待。
   - **核心机制**：彻底解耦 Rollout 生成集群与 Trainer 训练集群，提出**可中断 Rollout 生成**、并发配额驱动的**陈旧度硬控**，以及将行为策略与近端参考锚点解耦的异步 PPO/GRPO 裁剪目标。
   - **定量洞察与单卡复现桥梁**：在长程数学与代码推理任务上取得高达 **2.77×** 的训练吞吐加速且最终准确率持平甚至反超同步基线。本地无需千卡集群——只需编写一个双峰耗时分布模拟器（90% 轨迹 3 秒完成 + 10% 长尾轨迹 30 秒完成），即可定量复现“同步屏障等待气泡率”与“异步缓冲 + Staleness 裁剪”的有效吞吐对比曲线。
3. **DeepSeek-R1（arXiv 2025.01，`arXiv:2501.12948`）& DeepSeekMath（GRPO）— *Incentivizing Reasoning Capability in LLMs via Reinforcement Learning***
   - **核心问题**：在不依赖昂贵人工过程标注（PRM）和重型 Critic 价值网络的前提下，如何靠纯强化学习在大规模可验证任务上激发长链推理与自我纠错能力。
   - **核心机制**：采用 **GRPO**（同一 Prompt 采样 $G$ 条轨迹，以组内标准化得分 $\hat{A}_i=(r_i-\mu_r)/(\sigma_r+\varepsilon)$ 替代 Critic，配合 Schulman 无偏非负 KL 估计器 $e^{\log\pi_{\text{ref}}-\log\pi_\theta}-(\log\pi_{\text{ref}}-\log\pi_\theta)-1$），仅用确定性规则奖励（数学终态正确性 / 代码单测通过 + 思维格式合规）驱动训练，并辅以少量冷启动 SFT 解决纯 RL 早期可读性问题。
   - **定量洞察与单卡复现桥梁**：去除 Critic 立即释放 **~40%–50%** RL 显存，且纯终态可验证奖励会自发涌现“自我反思校验”与响应长度随步数平滑增长的现象。利用本节点第 3 节代码升级为 Lab 2（单卡 12–24GB + `Qwen2.5-0.5B/1.5B` LoRA + BF16 跑 50 步多轮工具 GRPO，并做 **Observation Mask 开/关消融**），即可在本地完整验证策略收敛与梯度污染现象。

#### 跨阶段知识网络衔接

- **确定性 Verifier 与沙箱评测**：衔接 [`eval-harness-ci`](../../02-agent-infra-advanced/eval-harness-ci/index.md)——生产级 Agent 评测里的沙箱终态单测判定器，正是 Coding Agentic RL 中最防作弊（Reward Hacking）的确定性 Verifier 奖励源。
- **分布式训练并行底座**：衔接 [`nccl-3d-parallel`](../../04-ai-infra-advanced/nccl-3d-parallel/index.md)——理解 Megatron TP/PP/DP 与 FSDP2 的真实张量切分布局，才能看懂 `3D-HybridEngine` 究竟在重排什么。
- **下游融合项目落地**：衔接 [`capstone-build`](../capstone-build/index.md) 蓝图 C，将高并发沙箱暖池、异步多轮 Rollout 与单卡 GRPO 闭环整合为高辨识度后训练 Infra 作品。

### 4.4 融通溯源速查（按需深挖）

| 类型 | 来源 | 已融通的核心要点 | 按需深挖入口 |
| :--- | :--- | :--- | :--- |
| 顶会论文 + 标杆源码 | **HybridFlow / verl** · EuroSys '25 | Single+Multi-Controller 混合编程模型、3D-HybridEngine 零冗余就地重切分、多轮 Tool Agent Loop | [`volcengine/verl`](https://github.com/volcengine/verl)（`ray_trainer.py` / `fsdp_vllm.py`） |
| 前沿顶会论文 + 源码 | **AReaL** · NeurIPS '25 | 全异步 Rollout/Trainer 物理分离、可中断生成热更权重、陈旧度门控与解耦 PPO/GRPO 裁剪 | [`inclusionAI/AReaL`](https://github.com/inclusionAI/AReaL) |
| 里程碑论文 + 仓库 | **DeepSeek-R1** · arXiv 2025.01 & **DeepSeekMath** | GRPO 去 Critic 显存减半、确定性规则/单测奖励、无偏非负 KL 估计与涌现长思维链 | [`deepseek-ai/DeepSeek-R1`](https://github.com/deepseek-ai/DeepSeek-R1)（`arXiv:2501.12948`） |
| 标杆对照源码 | **OpenRLHF** | Ray PlacementGroup 异构卡池调度、vLLM 异步引擎与 NCCL Broadcast 跨池权重同步 | [`OpenRLHF/OpenRLHF`](https://github.com/OpenRLHF/OpenRLHF)（`openrlhf/trainer/ray/`） |
| 多轮实战源码 | **Agent-R1** | 步骤级多轮 `ToolEnv` 轨迹封装、严格 **Observation Loss Masking** 与单卡复现范本 | [`AgentR1/Agent-R1`](https://github.com/AgentR1/Agent-R1) |

## 5. 知识掌握清单（可在 Studio 中勾选）

- [ ] 能画出完整 Agentic RL 单步数据流：Prompt 采样 → 多轮 Rollout + 沙箱交互 → Verifier 打分 → 优势估计 → Actor 更新 → Weight Sync
- [ ] 能从显存、模型副本数与通信量三方面定量对比 GRPO 与经典 PPO
- [ ] 讲清 `verl`（HybridFlow）的 Single-Controller 与 Multi-Controller 分工，以及 `3D-HybridEngine` 的零冗余权重重切分机理
- [ ] 能对比 Colocated 共卡模式与 Disaggregated 异步分离模式在气泡率、显存和 Off-Policy 滞后上的权衡
- [ ] 掌握治理长尾 Straggler 轨迹的三大工程手段（Partial Rollout、Oversampling、沙箱暖池与硬超时背压）
- [ ] 能精准写出多轮对话的 `loss_mask` 移位对齐代码，零 Off-by-one 误差地屏蔽所有 Observation Tokens
- [ ] 在单卡上独立跑通第 3 节 GRPO 闭环并观察奖励与显存曲线

## 6. 动手 Lab / 实战任务

### Lab 1：`verl` 架构精读与全链路时序图绘制
- **执行步骤**：克隆并精读 `volcengine/verl` 的 `ray_trainer.py` 与 `fsdp_vllm.py`（权重同步逻辑），在 `./notes/verl-arch.md` 中绘制一张完整时序图，标注 FSDP2 训练态权重如何卸载优化器、经 `AllGather` 重排进 vLLM TP 推理权重，并列出与 OpenRLHF 异步卡池的 4 项工程差异。
- **验收标准**：能指着源码行号讲清“显存峰值出现在哪一瞬间”“权重同步如何避免双倍显存”。

### Lab 2：单卡 0.5B/1.5B 模型多轮工具 GRPO 实战与 Mask 消融
- **执行步骤**：将第 3 节脚本升级为接入 `Qwen/Qwen2.5-0.5B-Instruct`（LoRA + BF16 + Gradient Checkpointing，单卡 12~24GB 可跑），构造 200 道确定性 Python 计算/列表处理题，跑 50 步 GRPO（$G=4$）。额外做一组消融：**故意关闭 Observation 掩码（全置 1）** 对比训练稳定性。
- **定量验收标准**：正确掩码组在 50 步内验证集工具调用准确率上升 **≥ 15%** 且 KL 散度保持平稳；关闭掩码组清晰复现 KL 飙升或幻觉输出 `<tool_response>` 现象，附完整训练日志与显存峰值记录。

## 7. 过关自检题（含折叠参考要点）

1. **为什么多轮 Agentic RL 必须用 `loss_mask` 把所有 Observation Tokens 掩码为 0？如果在做 Next-Token 移位（`shift_mask = pad_mask[:, 1:]`）时错位了 1 个 Token 会发生什么？**

<details><summary>参考思路与定量要点</summary>

- **必须掩码的原因**：Observation 是外部环境转移函数 $P(o_t \mid s_t, a_t)$ 的输出，不受策略参数 $\theta$ 控制。若计入梯度，正奖励会鼓励模型自己凭空编造工具返回文本（幻觉），负奖励会惩罚合法报错格式，同时把环境文本的超大 KL 散度错误归咎于策略。
- **错位 1 个 Token 的危害**：`logits[:, t]` 预测的是 `input_ids[:, t+1]`。若未左移对齐，Assistant 最后一个有效动作 Token（或 `<eos>`）可能被误遮，而 Observation 的第 1 个起始标签（如 `<tool_response>`）会被错算成梯度，直接导致模型学会在不该结束时提前终止或自发吐出环境标签。

</details>

2. **对比 Colocated（共卡分时 + 3D-HybridEngine）与 Disaggregated（独立 Rollout/Train 异步卡池），你如何根据集群规模和任务特征做选型？**

<details><summary>参考思路与定量要点</summary>

- **Colocated 选型条件**：中小规模集群（如 8~128 卡）、轨迹长度方差可控、追求严格 On-Policy 收敛与极高显存复用率。通过 `3D-HybridEngine` 消除额外副本，每张卡既服务吞吐又参与训练。
- **Disaggregated 异步选型条件**：千卡大集群 + 超长多轮 Coding/Research Agent（单条轨迹从 10 秒到 10 分钟不等）。此时同步等待的 Straggler 气泡可能吃掉 60% 以上算力，拆出独立 Rollout 卡池持续喂给缓冲队列，并限制最大策略滞后步数（如 $\Delta v \le 2$）配合重要性采样裁剪，能把有效吞吐拉高 2~3×。

</details>

3. **在 GRPO 相比 PPO 省掉 Critic 模型之后，整个系统的下一块显存与吞吐瓶颈转移到了哪里？**

<details><summary>参考思路与定量要点</summary>

- **显存转移**：Critic 消失后，Rollout 阶段的大组并发 KV Cache（$B \times G \times S$，尤其 $G=8\sim 16$ 且长思维链时）以及反向传播阶段的 Activations + Logits 巨型张量（`[B, S, 152K]` FP32 占数 GB）成为首要显存峰值，需要 Chunked Cross-Entropy / Liger-Kernel 与 Prefix Sharing 优化。
- **吞吐转移**：完全转移到 **Rollout 长尾解码 + 高并发沙箱执行 I/O**。

</details>

4. **当 1000 个并发 Coding Rollout 同时触发 `pytest` 或 Docker 编译时，系统最先崩溃的往往是哪一环？怎么用 Agent Infra 手段兜底？**

<details><summary>参考思路与定量要点</summary>

- **最先崩溃点**：宿主机级联资源枯竭——冷启动大量容器打爆 Docker Daemon / overlayfs inode、fork 炸弹耗尽内核 PID/内存、编译缓存并发写打满磁盘 IOPS，反过来阻塞 Rollout Worker 引发超时雪崩。
- **兜底架构**：① 预热固定规模的 **Warm Sandbox Pool**，按需借用并在归还时快照重置；② 沙箱网关加 **Semaphore 限流 + 有界排队背压**，严禁无界打穿宿主机；③ 为每个容器强制设定 cgroup CPU/Memory/PIDs/Wall-time 四个硬上限并配后台僵尸回收协程。

</details>
