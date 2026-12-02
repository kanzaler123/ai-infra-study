"""Stage 4 Lab (Reference Solution): Online Softmax & Tiled FlashAttention-2 Forward (Exact Numerical Equivalence)."""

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
    """Naive O(N^2) materialized attention baseline."""
    n, d = q.shape
    scale = 1.0 / math.sqrt(d)
    scores = (q @ k.T) * scale
    if causal:
        mask = torch.triu(torch.ones(n, n, dtype=torch.bool, device=q.device), diagonal=1)
        scores = scores.masked_fill(mask, float("-inf"))
    probs = torch.softmax(scores.float(), dim=-1).to(v.dtype)
    return probs @ v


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

    Returns (output O, logsumexp L, max_tile_elements) so tests can verify both
    numerical exactness and O(B_m * B_n) tile scratchpad bound (never N x N).
    """
    n, d = q.shape
    scale = 1.0 / math.sqrt(d)
    out = torch.empty_like(q, dtype=torch.float32)
    lse = torch.empty((n,), dtype=torch.float32, device=q.device)
    max_tile_elems = 0

    for i0 in range(0, n, block_m):
        i1 = min(n, i0 + block_m)
        qi = q[i0:i1].float()
        bm = i1 - i0

        m_i = torch.full((bm,), float("-inf"), dtype=torch.float32, device=q.device)
        l_i = torch.zeros((bm,), dtype=torch.float32, device=q.device)
        acc = torch.zeros((bm, d), dtype=torch.float32, device=q.device)

        # Causal upper bound skips entire upper-right masked blocks!
        j_end = i1 if causal else n
        for j0 in range(0, j_end, block_n):
            j1 = min(j_end, j0 + block_n)
            kj = k[j0:j1].float()
            vj = v[j0:j1].float()

            s_ij = (qi @ kj.T) * scale
            max_tile_elems = max(max_tile_elems, s_ij.numel())

            if causal and j1 > i0:
                row_idx = torch.arange(i0, i1, device=q.device)[:, None]
                col_idx = torch.arange(j0, j1, device=q.device)[None, :]
                s_ij = s_ij.masked_fill(col_idx > row_idx, float("-inf"))

            m_ij = torch.max(s_ij, dim=-1).values
            m_new = torch.maximum(m_i, m_ij)
            alpha = torch.exp(m_i - m_new)
            p_ij = torch.exp(s_ij - m_new[:, None])

            l_i = l_i * alpha + p_ij.sum(dim=-1)
            acc = acc * alpha[:, None] + (p_ij @ vj)
            m_i = m_new

        out[i0:i1] = acc / l_i[:, None]
        lse[i0:i1] = m_i + torch.log(l_i)

    return out.to(q.dtype), lse, max_tile_elems
