# Lab · 最小 LLM 训练与采样闭环 (`mini-llm-train-gen`)

- **硬件适配**：Tier 0（PyTorch CPU 运行，完全自包含、零外部数据集或权重下载，含现代模型的集成验收）。
- **红灯驱动流程**：
  1. 先运行 `python scripts/run-labs.py --node mini-llm-train-gen --no-record`，确认 6 项单测处于 `[TODO]` 红灯状态。
  2. 编辑 `./exercise.py`（紧凑模型骨架 `TinyCausalLM` 已为你备好），实现 6 个训练与采样核心函数。
  3. 运行 `python scripts/run-labs.py --node mini-llm-train-gen` 验收 6/6 绿灯。
  4. 运行故障注入演练 `python scripts/run-labs.py --node mini-llm-train-gen --mode bugs --no-record`。

## Kata 任务清单

在 `exercise.py` 中实现以下 6 个函数：

1. `cosine_lr_schedule(step, max_lr, min_lr, warmup_steps, max_steps)`：
   - `warmup_steps > 0` 且 `step < warmup_steps`：`max_lr * (step / warmup_steps)`；
   - `step >= max_steps`：`min_lr`；
   - 其余区间：`min_lr + 0.5 * (1 + cos(pi * (step - warmup_steps) / (max_steps - warmup_steps))) * (max_lr - min_lr)`。
2. `clip_grad_norm_(parameters, max_norm, eps=1e-6)`：不调用 `torch.nn.utils.clip_grad_norm_`，手工计算所有非空梯度的全局 L2 范数 `total_norm`，超过 `max_norm` 时原地缩放 `g.mul_(max_norm / (total_norm + eps))`，返回裁剪前 `total_norm`。
3. `sample_next_token(logits, temperature=1.0, top_k=None, top_p=None, generator=None)`：
   - 校验 `logits.ndim == 1`、`temperature >= 0.0`、`top_k >= 1`（若提供）、`0 < top_p <= 1.0`（若提供）；
   - `temperature == 0.0` 直接返回 `int(torch.argmax(logits).item())`（绝不除零！）；
   - 依次应用 `logits / temperature` → Top-k 过滤 → Top-p 核过滤 → `torch.multinomial(..., generator=generator)`。
4. `train_mini_lm(...)`：构建字符词表，构造右移 1 位的 `(x, y)` 批次，使用参数分组 AdamW + Cosine LR + `clip_grad_norm_` 训练 `TinyCausalLM`，返回包含 `model, stoi, itos, loss_history, initial_loss, final_loss` 的字典。
5. `generate_text(...)`：在 `torch.inference_mode()` 下自回归续写 `max_new_tokens` 个字符，每步自动将上下文裁剪到 `model.block_size` 以内。

6. `train_bpe_lm(...)`：用前两课组件完成按文档切分、仅在训练文本学习 BPE、训练、计算按词元加权的验证损失及贪心续写。接口和返回字段见[主讲义的收官练习](../index.md)。运行学习者模式前请先完成 BPE 和现代 Transformer 的练习。

## 渐进提示（卡壳时逐层展开）

<details>
<summary>提示 1：Top-p（核采样）如何安全保留“第一个跨过阈值”的词</summary>

```python
sorted_logits, sorted_idx = torch.sort(scaled, descending=True)
sorted_probs = torch.softmax(sorted_logits, dim=-1)
cum_probs = torch.cumsum(sorted_probs, dim=-1)
# 若排在自己之前的累积概率已 >= top_p，则剔除（第 0 个词永远保留！）
remove = (cum_probs - sorted_probs) >= top_p
remove[0] = False
sorted_logits = sorted_logits.masked_fill(remove, float("-inf"))
probs = torch.softmax(sorted_logits, dim=-1)
sampled_sorted = int(torch.multinomial(probs, num_samples=1, generator=generator).item())
return int(sorted_idx[sampled_sorted].item())
```
这种写法无需把排序后的张量 scatter 回原位置，既简洁又不会出现索引错位。

</details>

<details>
<summary>提示 2：全局 L2 梯度裁剪与参数分组 AdamW</summary>

```python
grads = [p.grad for p in parameters if p.grad is not None]
total_norm = math.sqrt(sum(g.detach().float().pow(2).sum().item() for g in grads))
if total_norm > max_norm:
    scale = max_norm / (total_norm + eps)
    for g in grads:
        g.mul_(scale)
return total_norm
```
AdamW 分组：`decay = [p for p in model.parameters() if p.requires_grad and p.dim() >= 2]`，`no_decay = [p for p in model.parameters() if p.requires_grad and p.dim() < 2]`。

</details>

<details>
<summary>提示 3：右移 1 位采样与超窗口续写防越界</summary>

- 训练批次：`ix = torch.randint(0, len(data) - seq_len - 1, (batch_size,), generator=g)`，
  `x = torch.stack([data[i : i + seq_len] for i in ix])`，
  `y = torch.stack([data[i + 1 : i + seq_len + 1] for i in ix])`。
- 续写防越界：每次前向只传 `ctx_cond = idx[:, -model.block_size:]`。

</details>

## 故障演练 (`bugs.py`)

`bugs.py` 注入了两个最经典的训推闭环事故：
- **Bug 1（`temperature = 0.0` 直接除零）**：演示不做贪心分支判断直接计算 `logits / 0.0` 引发的 `ZeroDivisionError` / `NaN`。
- **Bug 2（目标标签忘记右移 1 位 `y = x`）**：在真实微型语料上跑 60 步，亲眼目睹未右移模型 Loss 飞快跌至近 0、却在自回归生成时陷入无限单字复读的荒诞现象！
