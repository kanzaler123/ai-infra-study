"""Kata Exercise: Mini-LLM Training Loop, LR Schedule, Grad Clipping & Sampling.

`TinyCausalLM` is pre-provided as a compact CPU-friendly causal Transformer.
Implement the 5 core training & sampling functions below (zero external downloads).
Run verification from workspace root:
    python scripts/run-labs.py --node mini-llm-train-gen
"""

from __future__ import annotations

import math
from typing import Iterable

import torch
import torch.nn as nn
import torch.nn.functional as F


class _TinyBlock(nn.Module):
    """Compact Pre-Norm causal Transformer block (pre-provided for CPU speed)."""

    def __init__(self, d_model: int, n_heads: int) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.ln1 = nn.LayerNorm(d_model)
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.proj = nn.Linear(d_model, d_model, bias=False)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, 4 * d_model, bias=False),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model, bias=False),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        h = self.ln1(x)
        q, k, v = self.qkv(h).chunk(3, dim=-1)
        q = q.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        k = k.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        v = v.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(self.head_dim)
        mask = torch.triu(torch.ones((seq_len, seq_len), device=x.device, dtype=torch.bool), diagonal=1)
        attn = torch.softmax(scores.masked_fill(mask, float("-inf")), dim=-1)
        out = (attn @ v).transpose(1, 2).contiguous().view(bsz, seq_len, dim)
        x = x + self.proj(out)
        x = x + self.mlp(self.ln2(x))
        return x


class TinyCausalLM(nn.Module):
    """Self-contained tiny causal LM for fast Tier-0 CPU training & generation."""

    def __init__(
        self,
        vocab_size: int,
        d_model: int = 32,
        n_heads: int = 4,
        n_layers: int = 2,
        block_size: int = 16,
    ) -> None:
        super().__init__()
        self.vocab_size = vocab_size
        self.block_size = block_size
        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(block_size, d_model)
        self.blocks = nn.ModuleList([_TinyBlock(d_model, n_heads) for _ in range(n_layers)])
        self.ln_f = nn.LayerNorm(d_model)
        self.lm_head = nn.Linear(d_model, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, idx: torch.Tensor) -> torch.Tensor:
        _, seq_len = idx.shape
        if seq_len > self.block_size:
            raise ValueError(f"Sequence length {seq_len} exceeds block_size {self.block_size}.")
        pos = torch.arange(seq_len, device=idx.device)
        x = self.tok_emb(idx) + self.pos_emb(pos)
        for block in self.blocks:
            x = block(x)
        return self.lm_head(self.ln_f(x))


def cosine_lr_schedule(
    step: int,
    max_lr: float,
    min_lr: float,
    warmup_steps: int,
    max_steps: int,
) -> float:
    """Linear warmup [0, warmup_steps) -> cosine decay [warmup_steps, max_steps] -> min_lr."""
    # TODO(Kata): Implement 3-phase linear warmup + cosine annealing LR schedule
    raise NotImplementedError("Implement cosine_lr_schedule in exercise.py")


def clip_grad_norm_(
    parameters: Iterable[torch.nn.Parameter],
    max_norm: float,
    eps: float = 1e-6,
) -> float:
    """Clip global L2 norm of parameter gradients in-place and return the pre-clip L2 norm."""
    # TODO(Kata): Compute global L2 norm across non-None grads and scale in-place if > max_norm
    raise NotImplementedError("Implement clip_grad_norm_ in exercise.py")


def sample_next_token(
    logits: torch.Tensor,
    temperature: float = 1.0,
    top_k: int | None = None,
    top_p: float | None = None,
    generator: torch.Generator | None = None,
) -> int:
    """Sample a single token ID from 1D `logits` using temperature, top-k, and/or top-p.

    - Raise ValueError for non-1D logits, temperature < 0, top_k < 1, or top_p not in (0, 1].
    - If temperature == 0.0, return deterministic argmax without dividing by zero.
    """
    # TODO(Kata): Implement greedy (T=0), temperature scaling, top-k, top-p nucleus sampling
    raise NotImplementedError("Implement sample_next_token in exercise.py")


def train_mini_lm(
    corpus: str,
    steps: int = 120,
    seq_len: int = 16,
    batch_size: int = 12,
    d_model: int = 32,
    n_heads: int = 4,
    n_layers: int = 2,
    max_lr: float = 5e-3,
    seed: int = 42,
) -> dict:
    """Train TinyCausalLM on `corpus` with shifted next-token targets, AdamW, cosine LR, and grad clip.

    Returns dict with keys: 'model', 'stoi', 'itos', 'loss_history', 'initial_loss', 'final_loss'.
    """
    # TODO(Kata): Build char vocab, train loop with shifted targets (y = x[1:]), return results dict
    raise NotImplementedError("Implement train_mini_lm in exercise.py")


def generate_text(
    model: TinyCausalLM,
    stoi: dict[str, int],
    itos: dict[int, str],
    prompt: str,
    max_new_tokens: int,
    temperature: float = 0.8,
    top_k: int | None = None,
    top_p: float | None = None,
    seed: int = 42,
) -> str:
    """Autoregressively generate `max_new_tokens` characters from `prompt` under inference_mode.

    Must crop context to `model.block_size` before each forward pass so generation never overflows.
    """
    # TODO(Kata): Crop context to model.block_size, call sample_next_token iteratively, decode string
    raise NotImplementedError("Implement generate_text in exercise.py")


def train_bpe_lm(tokenizer, model_type, train_text, valid_text, prompt, *,
                 steps=30, seq_len=12, max_new_tokens=6):
    """Fit BPE on train_text, train model_type, score valid_text, then decode a continuation."""
    raise NotImplementedError("Complete the BPE and modern Transformer capstone")
