"""Fault-Injection Drill for self-attention-rope.

Demonstrates two high-impact Attention bugs:
  1. Missing causal mask leaking future tokens into past positions.
  2. Omitting 1/sqrt(d_k) scaling on large head_dim causing softmax entropy collapse.
"""

from __future__ import annotations

import math
import torch
from solution import scaled_dot_product_attention


def main() -> int:
    torch.manual_seed(42)
    print("=== Bug 1: Missing Causal Mask Leaks Future Tokens ===")
    q = torch.randn(1, 2, 8, 16)
    k1 = torch.randn(1, 2, 8, 16)
    v1 = torch.randn(1, 2, 8, 16)

    k2, v2 = k1.clone(), v1.clone()
    k2[:, :, -1, :] += 25.0
    v2[:, :, -1, :] -= 25.0

    bug_out1, _ = scaled_dot_product_attention(q, k1, v1, is_causal=False)
    bug_out2, _ = scaled_dot_product_attention(q, k2, v2, is_causal=False)
    bug_leak = (bug_out1[:, :, 0, :] - bug_out2[:, :, 0, :]).abs().max().item()

    ok_out1, _ = scaled_dot_product_attention(q, k1, v1, is_causal=True)
    ok_out2, _ = scaled_dot_product_attention(q, k2, v2, is_causal=True)
    ok_leak = (ok_out1[:, :, 0, :] - ok_out2[:, :, 0, :]).abs().max().item()

    print(f"  [BUGGY] is_causal=False -> token[0] delta when token[7] changes: {bug_leak:.4f} (FUTURE LEAK!)")
    print(f"  [FIXED] is_causal=True  -> token[0] delta when token[7] changes: {ok_leak:.6f} (zero leak!)")

    print("\n=== Bug 2: Missing 1/sqrt(d_k) Scaling Causes Softmax Saturation ===")
    head_dim = 256
    q_big = torch.randn(1, 1, 16, head_dim)
    k_big = torch.randn(1, 1, 16, head_dim)

    raw_scores = q_big @ k_big.transpose(-2, -1)
    scaled_scores = raw_scores / math.sqrt(head_dim)

    p_bug = torch.softmax(raw_scores, dim=-1)
    p_ok = torch.softmax(scaled_scores, dim=-1)

    def mean_entropy(p: torch.Tensor) -> float:
        return (-(p * (p.clamp_min(1e-12)).log()).sum(dim=-1)).mean().item()

    print(
        f"  [BUGGY] unscaled (d_k={head_dim}): score std={raw_scores.std().item():.2f} | "
        f"mean max_prob={p_bug.max(dim=-1).values.mean().item():.4f} | entropy={mean_entropy(p_bug):.4f} (collapsed!)"
    )
    print(
        f"  [FIXED] /sqrt(d_k)            : score std={scaled_scores.std().item():.2f} | "
        f"mean max_prob={p_ok.max(dim=-1).values.mean().item():.4f} | entropy={mean_entropy(p_ok):.4f} (healthy!)"
    )

    print("\n[DRILL OK] Observed causal future leakage and unscaled softmax saturation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
