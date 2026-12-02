"""Fault-Injection Drill for modern-transformer.

Demonstrates two architectural pitfalls:
  1. Using tensor.repeat() instead of repeat_interleave() scrambles GQA KV-group alignment.
  2. Deep Post-Norm vs Pre-Norm gradient norm disparity across stacked blocks without warmup.
"""

from __future__ import annotations

import torch
import torch.nn as nn
from solution import RMSNorm, SwiGLUFFN


class PostNormBlock(nn.Module):
    """Legacy Post-Norm block: x = Norm(x + FFN(x))."""

    def __init__(self, d_model: int) -> None:
        super().__init__()
        self.ffn = SwiGLUFFN(d_model)
        self.norm = RMSNorm(d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.norm(x + self.ffn(x))


class PreNormBlock(nn.Module):
    """Modern Pre-Norm block: x = x + FFN(Norm(x))."""

    def __init__(self, d_model: int) -> None:
        super().__init__()
        self.norm = RMSNorm(d_model)
        self.ffn = SwiGLUFFN(d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x + self.ffn(self.norm(x))


def main() -> int:
    torch.manual_seed(7)
    print("=== Bug 1: Wrong GQA KV Expansion (repeat vs repeat_interleave) ===")
    # 2 KV heads [K0, K1] expanded for 4 Query heads (group_size=2):
    # Correct grouped order:     [K0, K0, K1, K1]
    # Buggy interleaved repeat:  [K0, K1, K0, K1]
    k_kv = torch.tensor([[[[1.0]], [[9.0]]]])  # shape (1, 2, 1, 1)
    k_buggy = k_kv.repeat(1, 2, 1, 1).view(-1).tolist()
    k_fixed = k_kv.repeat_interleave(2, dim=1).view(-1).tolist()
    print(f"  [BUGGY] k.repeat(1, 2, 1, 1)       -> head keys = {k_buggy} (Q1/Q2 swapped KV groups!)")
    print(f"  [FIXED] k.repeat_interleave(2, 1)  -> head keys = {k_fixed} (Q0,Q1->K0; Q2,Q3->K1)")

    print("\n=== Bug 2: Deep Stack Gradient Balance (Post-Norm vs Pre-Norm, 16 layers) ===")
    d_model, depth = 32, 16
    x_post = torch.randn(4, 8, d_model)
    post_blocks = nn.ModuleList([PostNormBlock(d_model) for _ in range(depth)])
    h = x_post
    for blk in post_blocks:
        h = blk(h)
    h.pow(2).mean().backward()
    post_first = post_blocks[0].ffn.w1.weight.grad.norm().item()
    post_last = post_blocks[-1].ffn.w1.weight.grad.norm().item()

    torch.manual_seed(7)
    x_pre = torch.randn(4, 8, d_model)
    pre_blocks = nn.ModuleList([PreNormBlock(d_model) for _ in range(depth)])
    h = x_pre
    for blk in pre_blocks:
        h = blk(h)
    RMSNorm(d_model)(h).pow(2).mean().backward()
    pre_first = pre_blocks[0].ffn.w1.weight.grad.norm().item()
    pre_last = pre_blocks[-1].ffn.w1.weight.grad.norm().item()

    print(
        f"  [BUGGY/LEGACY] Post-Norm grad norm: layer0={post_first:.4f} vs layer15={post_last:.4f} "
        f"(ratio last/first = {post_last / max(post_first, 1e-12):.2f}x)"
    )
    print(
        f"  [FIXED/MODERN] Pre-Norm  grad norm: layer0={pre_first:.4f} vs layer15={pre_last:.4f} "
        f"(ratio last/first = {pre_last / max(pre_first, 1e-12):.2f}x)"
    )

    print("\n[DRILL OK] Observed GQA head misalignment and Post-Norm vs Pre-Norm gradient dynamics.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
