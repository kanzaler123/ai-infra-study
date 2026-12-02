"""Stage 3 Lab (Reference Solution): Exact KV Cache Memory Ledger & Causal Self-Attention With vs Without KV Cache."""

from __future__ import annotations

import math
import torch


def kv_cache_bytes(
    *,
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    seq_len: int,
    batch_size: int = 1,
    elem_bytes: int = 2,
) -> int:
    """Exact byte footprint: 2 (K & V) * L * n_kv * d_head * S * B * b."""
    return 2 * num_layers * num_kv_heads * head_dim * seq_len * batch_size * elem_bytes


def decode_attention_step_reference(
    q_all: torch.Tensor,
    k_all: torch.Tensor,
    v_all: torch.Tensor,
) -> torch.Tensor:
    """Full causal attention over [0..t] without KV reuse (recomputes every step)."""
    s, d = q_all.shape
    scale = 1.0 / math.sqrt(d)
    scores = (q_all @ k_all.T) * scale
    mask = torch.triu(torch.ones(s, s, dtype=torch.bool, device=q_all.device), diagonal=1)
    scores = scores.masked_fill(mask, float("-inf"))
    probs = torch.softmax(scores, dim=-1)
    return probs @ v_all


def decode_attention_with_kv_cache(
    q_all: torch.Tensor,
    k_all: torch.Tensor,
    v_all: torch.Tensor,
) -> tuple[torch.Tensor, int]:
    """Incremental decoding using cached K/V; returns (outputs, cache_tensor_nbytes)."""
    s, d = q_all.shape
    scale = 1.0 / math.sqrt(d)
    k_cache = torch.empty((s, d), dtype=k_all.dtype, device=k_all.device)
    v_cache = torch.empty((s, d), dtype=v_all.dtype, device=v_all.device)
    outputs = []
    for t in range(s):
        k_cache[t] = k_all[t]
        v_cache[t] = v_all[t]
        q_t = q_all[t : t + 1]
        scores = (q_t @ k_cache[: t + 1].T) * scale
        probs = torch.softmax(scores, dim=-1)
        outputs.append(probs @ v_cache[: t + 1])
    out = torch.cat(outputs, dim=0)
    return out, k_cache.nbytes + v_cache.nbytes
