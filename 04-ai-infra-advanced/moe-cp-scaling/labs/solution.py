"""Stage 4 Lab (Reference Solution): ZigZag Ring Attention, Aux-Free MoE Balancing & MoE Decode Bandwidth Model."""

from __future__ import annotations

import math
import torch


def _online_attn_block(
    qi: torch.Tensor,
    kj: torch.Tensor,
    vj: torch.Tensor,
    q_pos: torch.Tensor,
    k_pos: torch.Tensor,
    m_i: torch.Tensor,
    l_i: torch.Tensor,
    o_i: torch.Tensor,
    scale: float,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, int]:
    scores = torch.matmul(qi, kj.transpose(-1, -2)) * scale
    mask = k_pos[None, None, None, :] > q_pos[None, None, :, None]
    if bool(mask.all().item()):
        return m_i, l_i, o_i, 0
    scores = scores.masked_fill(mask, float("-inf"))
    row_max = scores.max(dim=-1, keepdim=True).values
    valid = torch.isfinite(row_max)
    m_new = torch.where(valid, torch.maximum(m_i, row_max), m_i)
    alpha = torch.where(torch.isfinite(m_i), torch.exp(m_i - m_new), torch.zeros_like(m_i))
    p = torch.where(valid, torch.exp(scores - m_new), torch.zeros_like(scores))
    l_new = alpha * l_i + p.sum(dim=-1, keepdim=True)
    o_new = alpha * o_i + torch.matmul(p, vj)
    active_pairs = int((~mask).sum().item())
    return m_new, l_new, o_new, active_pairs


def simulate_ring_attention_cp(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    cp_size: int = 4,
    zigzag: bool = True,
) -> tuple[torch.Tensor, list[int], float]:
    """Simulate Causal Ring Attention across `cp_size` ranks with Contiguous vs ZigZag partitioning.

    Args:
        q, k, v: Tensors of shape [B, H, N, D], where N is divisible by `2 * cp_size`.
    Returns:
        `(output [B, H, N, D], work_per_rank, load_skew_ratio)` where `load_skew_ratio = max(work)/min(work)`.
    """
    b, h, n, d = q.shape
    scale = 1.0 / math.sqrt(d)
    num_chunks = 2 * cp_size if zigzag else cp_size
    if n % num_chunks != 0:
        raise ValueError(f"Sequence length {n} must be divisible by {num_chunks}")
    c_len = n // num_chunks
    pos_all = torch.arange(n, device=q.device)

    rank_indices: list[torch.Tensor] = []
    for r in range(cp_size):
        if zigzag:
            c1, c2 = r, 2 * cp_size - 1 - r
            idx = torch.cat([pos_all[c1 * c_len : (c1 + 1) * c_len], pos_all[c2 * c_len : (c2 + 1) * c_len]])
        else:
            idx = pos_all[r * c_len : (r + 1) * c_len]
        rank_indices.append(idx)

    o_full = torch.empty_like(q)
    work_per_rank: list[int] = []
    for r in range(cp_size):
        q_idx = rank_indices[r]
        qr = q[:, :, q_idx, :].float()
        m_i = torch.full((b, h, q_idx.numel(), 1), float("-inf"), dtype=torch.float32, device=q.device)
        l_i = torch.zeros((b, h, q_idx.numel(), 1), dtype=torch.float32, device=q.device)
        o_i = torch.zeros_like(qr)
        rank_ops = 0

        for step in range(cp_size):
            src = (r - step) % cp_size
            k_idx = rank_indices[src]
            for s_idx in k_idx.split(c_len):
                m_i, l_i, o_i, ops = _online_attn_block(
                    qr,
                    k[:, :, s_idx, :].float(),
                    v[:, :, s_idx, :].float(),
                    q_idx,
                    s_idx,
                    m_i,
                    l_i,
                    o_i,
                    scale,
                )
                rank_ops += ops
        o_full[:, :, q_idx, :] = (o_i / l_i).to(q.dtype)
        work_per_rank.append(rank_ops)

    skew = max(work_per_rank) / max(1, min(work_per_rank))
    return o_full, work_per_rank, float(skew)


def aux_free_router_balance(
    logits_steps: list[torch.Tensor],
    *,
    top_k: int,
    gamma: float = 0.02,
    use_aux_free: bool = True,
) -> dict:
    """DeepSeek-V3 Auxiliary-Loss-Free dynamic bias router balancer.

    At each step:
      - `scores = sigmoid(logits)`
      - Select Top-K experts by `scores + bias` (if `use_aux_free`) else `scores`.
      - Compute `counts` per expert and `avg_load = (num_tokens * top_k) / num_experts`.
      - Update `bias = bias - gamma * sign(counts - avg_load)` (zero gradient interference!).
    """
    if not logits_steps:
        raise ValueError("logits_steps must be non-empty")
    num_experts = logits_steps[0].shape[-1]
    bias = torch.zeros(num_experts, dtype=torch.float32, device=logits_steps[0].device)
    max_to_avg_history: list[float] = []
    last_counts = torch.zeros(num_experts)

    for logits in logits_steps:
        scores = torch.sigmoid(logits.float())
        routing_scores = scores + bias if use_aux_free else scores
        topk_idx = torch.topk(routing_scores, k=top_k, dim=-1).indices
        counts = torch.bincount(topk_idx.reshape(-1), minlength=num_experts).float()
        avg_load = (logits.shape[0] * top_k) / num_experts
        max_to_avg_history.append((counts.max() / avg_load).item())
        last_counts = counts
        if use_aux_free:
            bias = bias - gamma * torch.sign(counts - avg_load)

    return {
        "initial_max_to_avg": max_to_avg_history[0],
        "final_max_to_avg": max_to_avg_history[-1],
        "history": max_to_avg_history,
        "final_bias": bias,
        "last_counts": last_counts,
    }


def moe_decode_expert_batch_model(
    *,
    b_global: int,
    num_experts: int,
    top_k: int,
    expert_weight_bytes: int,
    hbm_bw_bytes_s: float,
) -> dict:
    """Analytical MoE Decode batch dilution & coupon-collector expert activation bandwidth model.

    - Expected tokens per expert: `b_expert = b_global * top_k / num_experts`.
    - Under uniform independent routing per token, probability an expert is touched at least once:
      `p_active = 1 - (1 - top_k / num_experts) ** b_global`.
    - Expected distinct experts loaded from HBM: `E_active = num_experts * p_active`.
    - Total expert weight bytes read from HBM: `E_active * expert_weight_bytes`.
    """
    b_expert = (b_global * top_k) / num_experts
    p_active = 1.0 - (1.0 - (top_k / num_experts)) ** b_global
    expected_active_experts = num_experts * p_active
    total_weight_bytes = expected_active_experts * expert_weight_bytes
    weight_read_ms = (total_weight_bytes / hbm_bw_bytes_s) * 1e3
    return {
        "b_expert_expected": b_expert,
        "prob_expert_active": p_active,
        "expected_active_experts": expected_active_experts,
        "total_weight_bytes_read": total_weight_bytes,
        "weight_read_ms": weight_read_ms,
    }
