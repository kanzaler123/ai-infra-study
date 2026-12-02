"""Kata Exercise: Scaled Dot-Product Causal Self-Attention & RoPE.

Implement RoPE frequency tables, interleaved 2D rotation, causal scaled dot-product
attention, and multi-head CausalSelfAttention in PyTorch (CPU runnable, zero downloads).
Run verification from workspace root:
    python scripts/run-labs.py --node self-attention-rope
"""

from __future__ import annotations

import math
import torch
import torch.nn as nn


def precompute_rope_freqs(
    seq_len: int,
    head_dim: int,
    theta: float = 10000.0,
    device: torch.device | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Precompute (cos, sin) RoPE tables of shape (seq_len, head_dim // 2).

    Frequencies: inv_freq[i] = theta ** (-2*i / head_dim), angles[m, i] = m * inv_freq[i].
    Raise ValueError if seq_len <= 0, head_dim <= 0, or head_dim is odd.
    """
    # TODO(Kata): Validate arguments and compute (cos, sin) tables
    raise NotImplementedError("Implement precompute_rope_freqs in exercise.py")


def apply_rope(x: torch.Tensor, cos: torch.Tensor, sin: torch.Tensor) -> torch.Tensor:
    """Apply rotary position embedding to `x` of shape (..., seq_len, head_dim).

    Uses adjacent even/odd pairs (x[..., 0::2], x[..., 1::2]):
        out_even = x_even * cos - x_odd * sin
        out_odd  = x_even * sin + x_odd * cos
    """
    # TODO(Kata): Apply 2D rotation to interleaved (even, odd) pairs and re-interleave
    raise NotImplementedError("Implement apply_rope in exercise.py")


def scaled_dot_product_attention(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    is_causal: bool = True,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Compute scaled dot-product attention returning (output, attn_weights).

    Args:
        q: (..., T_q, D)
        k: (..., T_k, D)
        v: (..., T_k, D_v)
        is_causal: if True, mask strictly upper-triangular scores (j > i) with -inf before softmax.
    """
    # TODO(Kata): Compute QK^T / sqrt(D), apply causal mask if requested, softmax, and @ V
    raise NotImplementedError("Implement scaled_dot_product_attention in exercise.py")


class CausalSelfAttention(nn.Module):
    """Multi-head causal self-attention with optional RoPE on Q and K."""

    def __init__(
        self,
        d_model: int,
        n_heads: int,
        max_seq_len: int = 256,
        use_rope: bool = True,
        rope_theta: float = 10000.0,
    ) -> None:
        super().__init__()
        # TODO(Kata): Initialize q/k/v/o linear projections (bias=False) and optional RoPE buffers
        raise NotImplementedError("Implement CausalSelfAttention.__init__ in exercise.py")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Forward pass: x of shape (B, T, d_model) -> output of shape (B, T, d_model)."""
        # TODO(Kata): Project Q/K/V, split heads, apply RoPE to Q & K, run causal SDPA, project O
        raise NotImplementedError("Implement CausalSelfAttention.forward in exercise.py")
