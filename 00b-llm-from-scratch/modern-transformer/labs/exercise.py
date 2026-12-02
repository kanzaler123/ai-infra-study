"""Kata Exercise: Modern Transformer Architecture (RMSNorm + SwiGLU + GQA + Pre-Norm LM).

Implement the modern LLM building blocks in PyTorch (CPU runnable, zero downloads).
Run verification from workspace root:
    python scripts/run-labs.py --node modern-transformer
"""

from __future__ import annotations

import math
import torch
import torch.nn as nn
import torch.nn.functional as F


class RMSNorm(nn.Module):
    """Root Mean Square Layer Normalization (computed in fp32 for stability)."""

    def __init__(self, d_model: int, eps: float = 1e-6) -> None:
        super().__init__()
        # TODO(Kata): Store eps and initialize learnable weight of ones (shape: d_model)
        raise NotImplementedError("Implement RMSNorm.__init__ in exercise.py")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # TODO(Kata): Normalize x in float32 by rsqrt(mean(x^2) + eps), cast back, multiply weight
        raise NotImplementedError("Implement RMSNorm.forward in exercise.py")


class SwiGLUFFN(nn.Module):
    """SwiGLU gated feed-forward network: W2(SiLU(W1(x)) * W3(x)) with bias=False."""

    def __init__(self, d_model: int, hidden_dim: int | None = None) -> None:
        super().__init__()
        # TODO(Kata): Default hidden_dim to multiple of 8 near 8/3 * d_model; create w1, w3, w2 (bias=False)
        raise NotImplementedError("Implement SwiGLUFFN.__init__ in exercise.py")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # TODO(Kata): Return self.w2(F.silu(self.w1(x)) * self.w3(x))
        raise NotImplementedError("Implement SwiGLUFFN.forward in exercise.py")


class GroupedQueryAttention(nn.Module):
    """Causal Grouped-Query Attention (GQA) with RoPE on Q and K."""

    def __init__(
        self,
        d_model: int,
        n_heads: int,
        n_kv_heads: int,
        max_seq_len: int = 256,
        rope_theta: float = 10000.0,
    ) -> None:
        super().__init__()
        # TODO(Kata): Validate head divisibility, create q/k/v/o projections (bias=False) & RoPE buffers
        raise NotImplementedError("Implement GroupedQueryAttention.__init__ in exercise.py")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # TODO(Kata): Project Q/K/V, apply RoPE to Q & K, repeat_interleave KV heads, run causal attention
        raise NotImplementedError("Implement GroupedQueryAttention.forward in exercise.py")


class TransformerBlock(nn.Module):
    """Modern Pre-Norm Transformer decoder block."""

    def __init__(
        self,
        d_model: int,
        n_heads: int,
        n_kv_heads: int,
        max_seq_len: int = 256,
        ffn_hidden_dim: int | None = None,
        rope_theta: float = 10000.0,
    ) -> None:
        super().__init__()
        # TODO(Kata): Instantiate norm1, attn (GQA), norm2, ffn (SwiGLU)
        raise NotImplementedError("Implement TransformerBlock.__init__ in exercise.py")

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # TODO(Kata): Pre-Norm residual updates: x = x + attn(norm1(x)); x = x + ffn(norm2(x))
        raise NotImplementedError("Implement TransformerBlock.forward in exercise.py")


class ModernTransformerLM(nn.Module):
    """Full decoder-only modern Transformer Language Model."""

    def __init__(
        self,
        vocab_size: int,
        d_model: int,
        n_layers: int,
        n_heads: int,
        n_kv_heads: int | None = None,
        max_seq_len: int = 256,
        ffn_hidden_dim: int | None = None,
        tie_weights: bool = True,
    ) -> None:
        super().__init__()
        # TODO(Kata): Build tok_emb, ModuleList of TransformerBlock, final RMSNorm, lm_head (+ optional weight tying)
        raise NotImplementedError("Implement ModernTransformerLM.__init__ in exercise.py")

    def forward(self, idx: torch.Tensor) -> torch.Tensor:
        """Map token IDs (B, T) -> next-token logits (B, T, vocab_size)."""
        # TODO(Kata): Embed -> pass through blocks -> final norm -> lm_head
        raise NotImplementedError("Implement ModernTransformerLM.forward in exercise.py")
