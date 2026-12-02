"""Stage 4 Lab (Kata Exercise): Online Softmax & Tiled FlashAttention-2 Forward.

运行验证：
  python scripts/run-labs.py --node flash-attention --mode exercise
核对参考答案：
  python scripts/run-labs.py --node flash-attention --mode solution
"""

from __future__ import annotations

import math
import torch


def standard_attention(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    causal: bool = True,
) -> torch.Tensor:
    """Naive O(N^2) materialized attention baseline.

    Args:
        q, k, v: Tensors of shape [N, D].
        causal: Whether to apply upper-triangular causal mask.
    """
    # TODO(Kata): 实现标准 O(N^2) 注意力基线 (Q @ K^T)/sqrt(D) -> causal mask -> FP32 softmax -> @ V
    raise NotImplementedError("TODO(Kata): implement standard_attention")


def flash_attention_tiled_forward(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    block_m: int = 32,
    block_n: int = 32,
    causal: bool = True,
) -> tuple[torch.Tensor, torch.Tensor, int]:
    """FA-2 outer-Q inner-KV tiled forward with Online Softmax (FP32 accumulators).

    Requirements:
      - Outer loop tiles Q by block_m; inner loop tiles K, V by block_n (skip j0 >= i1 when causal).
      - Maintain running FP32 m_i, l_i, acc per Q-block using rescaling factor alpha = exp(m_i - m_new).
      - Finalize out[i0:i1] = acc / l_i[:, None] and lse[i0:i1] = m_i + log(l_i) ONCE after inner loop.
      - Track and return max_tile_elems = max(s_ij.numel()) proving never materializing N x N.
    """
    # TODO(Kata): 实现外 Q 内 KV 的 FlashAttention-2 分块前向与 Online Softmax，返回 (O, LSE, max_tile_elems)
    raise NotImplementedError("TODO(Kata): implement flash_attention_tiled_forward")
