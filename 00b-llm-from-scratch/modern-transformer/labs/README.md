# Lab · 组装现代 Transformer (`modern-transformer`)

- **硬件适配**：Tier 0（PyTorch CPU 运行，完全自包含，零外部下载）。
- **红灯驱动流程**：
  1. 先运行 `python scripts/run-labs.py --node modern-transformer --no-record`，确认 5 项单测处于 `[TODO]` 红灯状态。
  2. 编辑 `./exercise.py`，依次实现 `RMSNorm`、`SwiGLUFFN`、`GroupedQueryAttention`、`TransformerBlock` 与 `ModernTransformerLM`。
  3. 运行 `python scripts/run-labs.py --node modern-transformer` 验收 5/5 绿灯。
  4. 运行故障注入演练 `python scripts/run-labs.py --node modern-transformer --mode bugs --no-record`。

## Kata 任务清单

在 `exercise.py` 中实现：

1. `RMSNorm(d_model, eps=1e-6)`：在 `float32` 下计算均方根倒数并归一化，再还原 `x.dtype` 乘以可学习 `self.weight`（初始化全 1）。
2. `SwiGLUFFN(d_model, hidden_dim=None)`：无偏置三线性层 `w1` (gate)、`w3` (up)、`w2` (down)；当 `hidden_dim is None` 时取最接近 `int(8 * d_model / 3)` 的 8 的倍数（至少 8）；前向计算 `w2(F.silu(w1(x)) * w3(x))`。
3. `GroupedQueryAttention(d_model, n_heads, n_kv_heads, max_seq_len=256, rope_theta=10000.0)`：
   - 校验 `d_model % n_heads == 0`、`n_heads % n_kv_heads == 0`、`head_dim % 2 == 0`；
   - `k_proj` / `v_proj` 输出维度仅为 `n_kv_heads * head_dim`；
   - 对 Q、K 施加 RoPE，用 `repeat_interleave(n_heads // n_kv_heads, dim=1)` 扩展 KV 头并做因果缩放点积注意力。
4. `TransformerBlock`：Pre-Norm 残差块 `x = x + attn(norm1(x))` 与 `x = x + ffn(norm2(x))`。
5. `ModernTransformerLM`：`tok_emb` → $L$ 层 `TransformerBlock` → `norm_f` → `lm_head`；当 `tie_weights=True` 时共享 `lm_head.weight = tok_emb.weight`。

## 渐进提示（卡壳时逐层展开）

<details>
<summary>提示 1：RMSNorm 的 FP32 稳健实现</summary>

```python
x_fp32 = x.float()
inv_rms = torch.rsqrt(x_fp32.pow(2).mean(dim=-1, keepdim=True) + self.eps)
return (x_fp32 * inv_rms).to(x.dtype) * self.weight
```

</details>

<details>
<summary>提示 2：GQA 的 K/V 分组展开</summary>

```python
group_size = self.n_heads // self.n_kv_heads
if group_size > 1:
    k = k.repeat_interleave(group_size, dim=1)
    v = v.repeat_interleave(group_size, dim=1)
```
记住先对原始 `n_kv_heads` 维度的 `k` 施加 RoPE，再 `repeat_interleave`，这样连 RoPE 计算量也省了 `group_size` 倍！

</details>

<details>
<summary>提示 3：Weight Tying 的正确写法</summary>

```python
self.tok_emb = nn.Embedding(vocab_size, d_model)
self.lm_head = nn.Linear(d_model, vocab_size, bias=False)
if tie_weights:
    self.lm_head.weight = self.tok_emb.weight
```
PyTorch 的 `nn.Linear(in_features=d_model, out_features=vocab_size)` 权重形状恰好是 `(vocab_size, d_model)`，与 `nn.Embedding(vocab_size, d_model).weight` 完全一致，直接引用赋值即可共享同一块存储（`data_ptr()` 相同）。

</details>

## 故障演练 (`bugs.py`)

`bugs.py` 演示两个架构拼装中的真实陷阱：
- **Bug 1（GQA 错用 `repeat` 代替 `repeat_interleave`）**：交错重复虽然不报维度错，却把 Query 头和 KV 组彻底错配，导致输出误差巨大。
- **Bug 2（Post-Norm 堆叠深层导致浅层/深层梯度失衡）**：对比 16 层无 Warmup 堆叠下 Post-Norm 与 Pre-Norm 的梯度范数分布差异。
