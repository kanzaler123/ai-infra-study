"""Stage 4 Fault-Injection Drills: FlashAttention Online Softmax Bugs."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import flash_attention_tiled_forward, standard_attention


def drill_1_missing_alpha_rescaling_corrupts_output() -> None:
    """Fault 1: Forgetting to rescale previous `acc` and `l_i` by exp(m_old - m_new) across KV tiles."""
    print("=== Drill 1: 跨 KV 块更新 m_new 时漏乘重缩放因子 alpha=exp(m_old-m_new) ===")
    torch.manual_seed(7)
    n, d = 64, 32
    q, k, v = torch.randn(n, d), torch.randn(n, d), torch.randn(n, d)
    ref = standard_attention(q, k, v, causal=False)
    good_out, _, _ = flash_attention_tiled_forward(q, k, v, block_m=16, block_n=16, causal=False)

    # Buggy tiled loop: forgets `alpha` when m_i increases on later KV tiles!
    scale = 1.0 / math.sqrt(d)
    bad_out = torch.empty_like(q)
    for i0 in range(0, n, 16):
        i1 = min(n, i0 + 16)
        qi = q[i0:i1]
        m_i = torch.full((i1 - i0,), float("-inf"))
        l_i = torch.zeros((i1 - i0,))
        acc = torch.zeros((i1 - i0, d))
        for j0 in range(0, n, 16):
            j1 = min(n, j0 + 16)
            s_ij = (qi @ k[j0:j1].T) * scale
            m_new = torch.maximum(m_i, s_ij.max(dim=-1).values)
            p_ij = torch.exp(s_ij - m_new[:, None])
            # BUG: missing `* torch.exp(m_i - m_new)` on old l_i and acc!
            l_i = l_i + p_ij.sum(dim=-1)
            acc = acc + (p_ij @ v[j0:j1])
            m_i = m_new
        bad_out[i0:i1] = acc / l_i[:, None]

    good_err = (ref - good_out).abs().max().item()
    bad_err = (ref - bad_out).abs().max().item()
    print(f"  正确 Online Softmax max_err = {good_err:.2e}")
    print(f"  漏乘 alpha 重缩放   max_err = {bad_err:.2e} (前后块指数基准错位，输出完全失真!)")
    assert good_err < 1e-5
    assert bad_err > 0.1
    print("  [根治] 每次 m_new 刷新，必须同步将旧 l_i 与 acc 乘以 exp(m_old - m_new) 对齐同一基准。\n")


def drill_2_fp16_overflow_without_safe_max_subtraction() -> None:
    """Fault 2: Computing exp(S) directly in FP16 without subtracting row max overflows to NaN."""
    print("=== Drill 2: FP16 下不做 Safe Softmax 减最大值直接 exp() 触发 inf/NaN 雪崩 ===")
    torch.manual_seed(0)
    # Scores around ~15 (common with large Q/K norms): exp(15) = 3.26e6 > FP16 max (65504)!
    scores = torch.tensor([[14.0, 15.0, 12.0, 13.0]], dtype=torch.float16)
    naive_exp = torch.exp(scores)
    naive_probs = naive_exp / naive_exp.sum(dim=-1, keepdim=True)

    safe_scores = scores.float() - scores.float().max(dim=-1, keepdim=True).values
    safe_probs = torch.exp(safe_scores) / torch.exp(safe_scores).sum(dim=-1, keepdim=True)

    print(f"  无减最大值 FP16 exp 概率 = {naive_probs.tolist()} (直接 inf/inf = NaN!)")
    print(f"  FP32 Safe Softmax 概率   = {[round(x, 4) for x in safe_probs[0].tolist()]}")
    assert torch.isnan(naive_probs).any()
    assert torch.isfinite(safe_probs).all()
    print("  [根治] 始终在 FP32 累加器内先减块内/在线最大值 m_new 再 exp()，且最后只做一次除 l_i。\n")


if __name__ == "__main__":
    drill_1_missing_alpha_rescaling_corrupts_output()
    drill_2_fp16_overflow_without_safe_max_subtraction()
    print("All FlashAttention fault drills completed cleanly.")
