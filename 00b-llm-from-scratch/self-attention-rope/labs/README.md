# Lab · 自注意力、因果掩码与 RoPE (`self-attention-rope`)

- **硬件适配**：Tier 0（PyTorch CPU 运行，零外部数据集或权重下载）。
- **红灯驱动流程**：
  1. 先运行 `python scripts/run-labs.py --node self-attention-rope --no-record`，确认 5 项单测处于 `[TODO]` 红灯状态。
  2. 编辑 `./exercise.py`，实现 `precompute_rope_freqs`、`apply_rope`、`scaled_dot_product_attention` 与 `CausalSelfAttention`。
  3. 运行 `python scripts/run-labs.py --node self-attention-rope` 验收 5/5 绿灯。
  4. 运行故障注入演练 `python scripts/run-labs.py --node self-attention-rope --mode bugs --no-record`。

## Kata 任务清单

在 `exercise.py` 中实现：

1. `precompute_rope_freqs(seq_len, head_dim, theta=10000.0, device=None)`：
   - 校验 `head_dim > 0` 且为偶数、`seq_len > 0`（否则抛 `ValueError`）；
   - 按 $\theta_i = \text{theta}^{-2i / d}$ 与 $m \in [0, T-1]$ 返回 `(cos, sin)`，形状均为 `(seq_len, head_dim // 2)`。
2. `apply_rope(x, cos, sin)`：
   - 输入 `x` 形状为 `(..., T, D)`；取相邻偶奇维 `x[..., 0::2]` 与 `x[..., 1::2]` 执行 2D 正交旋转并交错拼回原形状。
3. `scaled_dot_product_attention(q, k, v, is_causal=True)`：
   - 计算 `(q @ k.transpose(-2, -1)) / math.sqrt(D)`；
   - `is_causal=True` 时对严格上三角（`diagonal=1`）填 `float("-inf")`；
   - Softmax 得到注意力权重 `attn`，返回 `(attn @ v, attn)`。
4. `CausalSelfAttention(nn.Module)`：
   - 无偏置线性投影 `q_proj`, `k_proj`, `v_proj`, `o_proj`；
   - 拆分多头 `(B, H, T, D)`，仅对 `q` 与 `k` 施加 RoPE（不旋转 `v`），调用 `scaled_dot_product_attention` 并还原 `(B, T, d_model)`。

## 渐进提示（卡壳时逐层展开）

<details>
<summary>提示 1：RoPE 偶奇交错旋转的 4 行 PyTorch 写法</summary>

```python
t = x.size(-2)
c = cos[:t].to(dtype=x.dtype, device=x.device)
s = sin[:t].to(dtype=x.dtype, device=x.device)
x_even, x_odd = x[..., 0::2], x[..., 1::2]
out_even = x_even * c - x_odd * s
out_odd = x_even * s + x_odd * c
return torch.stack((out_even, out_odd), dim=-1).flatten(-2)
```
由于 `(T, D/2)` 在末尾两维与 `(..., T, D/2)` 自动左广播对齐，支持任意批次/多头前缀维度。

</details>

<details>
<summary>提示 2：因果掩码与非方阵兼容写法</summary>

```python
tq, tk = q.size(-2), k.size(-2)
mask = torch.triu(torch.ones((tq, tk), device=q.device, dtype=torch.bool), diagonal=1)
scores = scores.masked_fill(mask, float("-inf"))
```
不要忘了 `device=q.device`，并确保在 `torch.softmax(scores, dim=-1)` **之前**施加掩码。

</details>

<details>
<summary>提示 3：多头拼接前为何要加 .contiguous()</summary>

`out.transpose(1, 2)` 交换了 `H` 和 `T` 维度，使底层步长不再连续；合并成 `(B, T, d_model)` 时应写成 `out.transpose(1, 2).contiguous().view(B, T, self.d_model)`。

</details>

## 故障演练 (`bugs.py`)

`bugs.py` 注入了两个自注意力实现中最致命的真实 Bug：
- **Bug 1（漏加因果掩码）**：篡改序列最后一个未来 Token 后，位置 0 的输出竟然跟着发生变化（严重未来泄露）。
- **Bug 2（漏除 $\sqrt{d_k}$ 缩放因子）**：在 `head_dim=256` 上未缩放的注意力分数方差暴涨，Softmax 熵坍缩至接近 `0`，导致梯度严重饱和消失。
