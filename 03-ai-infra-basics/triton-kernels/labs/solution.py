"""Stage 3 Lab (Reference Solution): Block-Tiled Fused Softmax, Fused RMSNorm & HBM Traffic Ledger."""

from __future__ import annotations

import torch


def block_tiled_fused_softmax(x: torch.Tensor, *, block_size: int = 64) -> tuple[torch.Tensor, dict]:
    """Block-tiled online safe softmax (FP32 internal accumulation) + HBM traffic telemetry.

    Simulates Triton's blockwise tiled reduction over arbitrary non-power-of-2 column width N,
    reading each row once (pass-1 online max/sum when block_size >= N, or 2-pass tiled when N > block_size)
    while avoiding intermediate N-wide HBM tensors produced by unfused eager ops.
    """
    assert x.ndim == 2, "Expected 2D tensor [M, N]"
    m, n = x.shape
    elem_bytes = x.element_size()
    out = torch.empty_like(x)

    for r in range(m):
        row = x[r]
        # Pass 1 (online blockwise max & denominator): identical math to Triton block reduction
        m_running = torch.tensor(float("-inf"), dtype=torch.float32, device=x.device)
        l_running = torch.tensor(0.0, dtype=torch.float32, device=x.device)
        for c0 in range(0, n, block_size):
            c1 = min(n, c0 + block_size)
            tile = row[c0:c1].float()
            # Emulate masked padding with -inf so padded lanes never corrupt max or sum
            if c1 - c0 < block_size:
                pad = torch.full((block_size - (c1 - c0),), float("-inf"), dtype=torch.float32, device=x.device)
                tile_padded = torch.cat([tile, pad], dim=0)
            else:
                tile_padded = tile
            m_tile = tile_padded.max()
            m_new = torch.maximum(m_running, m_tile)
            l_running = l_running * torch.exp(m_running - m_new) + torch.exp(tile_padded - m_new).sum()
            m_running = m_new

        # Pass 2: normalize and write once
        for c0 in range(0, n, block_size):
            c1 = min(n, c0 + block_size)
            tile = row[c0:c1].float()
            out[r, c0:c1] = (torch.exp(tile - m_running) / l_running).to(x.dtype)

    v = m * n * elem_bytes
    # Single-block fits entirely in SRAM (1 read + 1 write = 2V); multi-tile reads input twice + 1 write = 3V
    fused_bytes = 2 * v if block_size >= n else 3 * v
    unfused_bytes = 8 * v  # max(1V) + sub(2V) + exp(2V) + sum(1V) + div(2V) = 8V
    stats = {
        "tensor_bytes": v,
        "unfused_hbm_bytes": unfused_bytes,
        "fused_hbm_bytes": fused_bytes,
        "traffic_reduction": unfused_bytes / fused_bytes,
    }
    return out, stats


def block_tiled_fused_rmsnorm(
    x: torch.Tensor,
    weight: torch.Tensor,
    *,
    eps: float = 1e-6,
    block_size: int = 64,
) -> tuple[torch.Tensor, dict]:
    """Block-tiled Fused RMSNorm with FP32 square-sum accumulation + HBM traffic ledger."""
    assert x.ndim == 2 and weight.ndim == 1 and x.shape[1] == weight.shape[0]
    m, n = x.shape
    elem_bytes = x.element_size()
    out = torch.empty_like(x)

    for r in range(m):
        row = x[r]
        sum_sq = torch.tensor(0.0, dtype=torch.float32, device=x.device)
        for c0 in range(0, n, block_size):
            c1 = min(n, c0 + block_size)
            tile = row[c0:c1].float()
            # Masked padding uses other=0.0 so out-of-bounds lanes contribute 0 to sum_sq
            sum_sq = sum_sq + (tile * tile).sum()
        rstd = torch.rsqrt(sum_sq / n + eps)
        for c0 in range(0, n, block_size):
            c1 = min(n, c0 + block_size)
            tile = row[c0:c1].float()
            w_tile = weight[c0:c1].float()
            out[r, c0:c1] = (tile * rstd * w_tile).to(x.dtype)

    v = m * n * elem_bytes
    w_bytes = n * weight.element_size()
    # Unfused eager: pow2(2V) + mean(1V) + mul_rstd(2V) + mul_w(2V + w_bytes) = 7V + w_bytes
    unfused_bytes = 7 * v + w_bytes
    # Fused: single-block 1 read X + 1 read W(cached) + 1 write Y = 2V + w_bytes; multi-tile 3V + w_bytes
    fused_bytes = (2 * v if block_size >= n else 3 * v) + w_bytes
    stats = {
        "tensor_bytes": v,
        "unfused_hbm_bytes": unfused_bytes,
        "fused_hbm_bytes": fused_bytes,
        "traffic_reduction": unfused_bytes / fused_bytes,
    }
    return out, stats
