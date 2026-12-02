"""Stage 3 Lab (Kata Exercise): Exact KV Cache Memory Ledger & Incremental Cached Decoding.

运行验证：
  python scripts/run-labs.py --node kv-cache-phases --mode exercise
核对参考答案：
  python scripts/run-labs.py --node kv-cache-phases --mode solution
"""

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
    # TODO(Kata): 按 2 * L * n_kv * d_head * S * B * elem_bytes 精确计算 KV Cache 字节数
    raise NotImplementedError("TODO(Kata): implement kv_cache_bytes")


def decode_attention_step_reference(
    q_all: torch.Tensor,
    k_all: torch.Tensor,
    v_all: torch.Tensor,
) -> torch.Tensor:
    """Full causal attention over [0..t] without KV reuse (recomputes every step).

    Args:
        q_all, k_all, v_all: Tensors of shape [S, D].
    Returns:
        Causal self-attention output tensor of shape [S, D].
    """
    # TODO(Kata): 计算缩放点积分数 (Q @ K^T) / sqrt(D)，加上三角 Causal Mask (-inf)，再做 Softmax @ V
    raise NotImplementedError("TODO(Kata): implement decode_attention_step_reference")


def decode_attention_with_kv_cache(
    q_all: torch.Tensor,
    k_all: torch.Tensor,
    v_all: torch.Tensor,
) -> tuple[torch.Tensor, int]:
    """Incremental decoding using cached K/V; returns (outputs, cache_tensor_nbytes).

    Requirements:
      - Pre-allocate k_cache and v_cache of shape [S, D] with matching dtype/device.
      - At each step t in 0..S-1, append k_all[t], v_all[t] into cache, compute attention
        using only q_all[t:t+1] against k_cache[:t+1], v_cache[:t+1].
      - Return (concatenated outputs [S, D], k_cache.nbytes + v_cache.nbytes).
    """
    # TODO(Kata): 预分配 k_cache/v_cache，逐 step 写入并增量计算单步注意力，返回 (out, cache_bytes)
    raise NotImplementedError("TODO(Kata): implement decode_attention_with_kv_cache")
