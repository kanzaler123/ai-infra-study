"""Stage 4 Lab (Kata Exercise): Ring-AllReduce Simulator & Megatron-LM Column/Row Tensor Parallelism.

运行验证：
  python scripts/run-labs.py --node nccl-3d-parallel --mode exercise
核对参考答案：
  python scripts/run-labs.py --node nccl-3d-parallel --mode solution
"""

from __future__ import annotations

import torch
import torch.nn.functional as F


def ring_allreduce_simulate(rank_tensors: list[torch.Tensor]) -> tuple[list[torch.Tensor], dict]:
    """Step-by-step Ring-AllReduce (Scatter-Reduce + AllGather) across N ranks.

    Requirements:
      - Split each rank's flattened tensor into `N = len(rank_tensors)` equal chunks.
      - Phase 1 (Scatter-Reduce, N-1 steps): rank r sends chunk `(r - step) % N` to `(r + 1) % N`,
        receives from `(r - 1) % N`, and accumulates into chunk `(r - step - 1) % N`.
      - Phase 2 (AllGather, N-1 steps): rank r forwards reduced chunk `(r - step + 1) % N`
        and overwrites chunk `(r - step) % N` with data received from `(r - 1) % N`.
      - Avoid in-place mutation so PyTorch autograd flows cleanly through the simulation!
      - Return `(reduced_tensors, stats)` with keys:
        "world_size", "total_steps", "bytes_sent_per_rank", "theory_bytes_per_rank".
    """
    # TODO(Kata): 实现两阶段 Ring-AllReduce（N-1 步 Scatter-Reduce + N-1 步 AllGather）并统计单卡发送字节数
    raise NotImplementedError("TODO(Kata): implement ring_allreduce_simulate")


def ring_allreduce_time_s(
    tensor_bytes: int,
    world_size: int,
    *,
    latency_s: float,
    link_bw_bytes_s: float,
) -> float:
    """Alpha-Beta Ring-AllReduce latency: T = 2*(N-1)*alpha + 2*((N-1)/N)*(Psi / B)."""
    # TODO(Kata): 按 alpha-beta 通信模型计算 Ring-AllReduce 耗时（秒）
    raise NotImplementedError("TODO(Kata): implement ring_allreduce_time_s")


def megatron_tp_mlp_forward(
    x: torch.Tensor,
    w1: torch.Tensor,
    w2: torch.Tensor,
    *,
    tp_size: int = 2,
) -> tuple[torch.Tensor, dict]:
    """Megatron-LM ColumnParallel(w1) -> GeLU -> RowParallel(w2) -> 1 AllReduce exact equivalence.

    Requirements:
      - Slice w1 along column dim (dim=1) and w2 along row dim (dim=0) into `tp_size` shards.
      - Compute local partial outputs `F.gelu(x @ w1_r) @ w2_r` on each rank (zero mid-MLP comm!).
      - Combine partial outputs with a single `ring_allreduce_simulate` call.
      - Return `(output_tensor, {"tp_size": tp_size, "allreduce_count": 1, "comm_bytes_per_rank": ...})`.
    """
    # TODO(Kata): 实现 Megatron 列切 w1 -> 本地 GeLU -> 行切 w2 -> 单次 Ring-AllReduce 的 TP MLP
    raise NotImplementedError("TODO(Kata): implement megatron_tp_mlp_forward")
