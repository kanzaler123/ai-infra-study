"""Stage 4 Lab (Reference Solution): Ring-AllReduce Simulator & Megatron-LM Column/Row Tensor Parallelism."""

from __future__ import annotations

import torch
import torch.nn.functional as F


def ring_allreduce_simulate(rank_tensors: list[torch.Tensor]) -> tuple[list[torch.Tensor], dict]:
    """Step-by-step differentiable Ring-AllReduce (Scatter-Reduce + AllGather) across N ranks.

    Returns `(reduced_tensors, stats)` where every rank holds the exact element-wise sum
    and `stats` verifies per-rank bytes sent == 2 * (N - 1) / N * tensor_bytes.
    """
    world = len(rank_tensors)
    if world < 1:
        raise ValueError("rank_tensors must be non-empty")
    orig_shape = rank_tensors[0].shape
    flat_len = rank_tensors[0].numel()
    if flat_len % world != 0:
        raise ValueError(f"Tensor numel ({flat_len}) must be divisible by world_size ({world})")

    # Split each rank's flattened tensor into `world` equal chunks
    chunks: list[list[torch.Tensor]] = [
        list(t.reshape(-1).chunk(world)) for t in rank_tensors
    ]
    chunk_bytes = chunks[0][0].numel() * chunks[0][0].element_size()
    bytes_sent_per_rank = 0
    total_steps = 0

    # Phase 1: Scatter-Reduce (N - 1 steps)
    for step in range(world - 1):
        sent = [chunks[r][(r - step) % world] for r in range(world)]
        for r in range(world):
            left = (r - 1) % world
            r_idx = (r - step - 1) % world
            chunks[r][r_idx] = chunks[r][r_idx] + sent[left]
        bytes_sent_per_rank += chunk_bytes
        total_steps += 1

    # Phase 2: AllGather (N - 1 steps)
    for step in range(world - 1):
        sent = [chunks[r][(r - step + 1) % world] for r in range(world)]
        for r in range(world):
            left = (r - 1) % world
            r_idx = (r - step) % world
            chunks[r][r_idx] = sent[left]
        bytes_sent_per_rank += chunk_bytes
        total_steps += 1

    out = [torch.cat(chunks[r], dim=0).reshape(orig_shape) for r in range(world)]
    tensor_bytes = flat_len * rank_tensors[0].element_size()
    stats = {
        "world_size": world,
        "total_steps": total_steps,
        "bytes_sent_per_rank": bytes_sent_per_rank,
        "theory_bytes_per_rank": 2.0 * (world - 1) / world * tensor_bytes,
    }
    return out, stats


def ring_allreduce_time_s(
    tensor_bytes: int,
    world_size: int,
    *,
    latency_s: float,
    link_bw_bytes_s: float,
) -> float:
    """Alpha-Beta Ring-AllReduce latency: T = 2*(N-1)*alpha + 2*((N-1)/N)*(Psi / B)."""
    n = world_size
    return 2.0 * (n - 1) * latency_s + 2.0 * ((n - 1) / n) * (tensor_bytes / link_bw_bytes_s)


def megatron_tp_mlp_forward(
    x: torch.Tensor,
    w1: torch.Tensor,
    w2: torch.Tensor,
    *,
    tp_size: int = 2,
) -> tuple[torch.Tensor, dict]:
    """Megatron-LM ColumnParallel(w1) -> GeLU -> RowParallel(w2) -> 1 AllReduce exact equivalence.

    Args:
        x:  [B, D_in]
        w1: [D_in, D_hidden] (split by columns across tp_size ranks)
        w2: [D_hidden, D_out] (split by rows across tp_size ranks)
    """
    d_hidden = w1.shape[1]
    if d_hidden % tp_size != 0:
        raise ValueError("d_hidden must be divisible by tp_size")
    shard = d_hidden // tp_size

    partials: list[torch.Tensor] = []
    for r in range(tp_size):
        w1_r = w1[:, r * shard : (r + 1) * shard]  # ColumnParallel shard
        w2_r = w2[r * shard : (r + 1) * shard, :]  # RowParallel shard
        # Elementwise GeLU needs ZERO communication between ColumnParallel & RowParallel!
        z_r = F.gelu(x @ w1_r)
        partials.append(z_r @ w2_r)

    reduced_list, comm_stats = ring_allreduce_simulate(partials)
    return reduced_list[0], {
        "tp_size": tp_size,
        "allreduce_count": 1,
        "comm_bytes_per_rank": comm_stats["bytes_sent_per_rank"],
    }
