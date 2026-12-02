"""Stage 3 Lab (Kata Exercise): Block-Tiled Fused Softmax, Fused RMSNorm & HBM Traffic Ledger.

运行验证：
  python scripts/run-labs.py --node triton-kernels --mode exercise
核对参考答案：
  python scripts/run-labs.py --node triton-kernels --mode solution
"""

from __future__ import annotations

import torch


def block_tiled_fused_softmax(x: torch.Tensor, *, block_size: int = 64) -> tuple[torch.Tensor, dict]:
    """Block-tiled online safe softmax (FP32 internal accumulation) + HBM traffic telemetry.

    Requirements:
      - Input x has shape [M, N] (N may not be a multiple of block_size).
      - Tile columns by `block_size`; cast each tile to FP32, pad tail lanes with -inf
        when computing running max & exp denominator (never let 0.0 corrupt all-negative rows!).
      - Return (out, stats) where stats contains:
        * "tensor_bytes": V = M * N * elem_bytes
        * "unfused_hbm_bytes": 8 * V (5 eager kernels: max 1V + sub 2V + exp 2V + sum 1V + div 2V)
        * "fused_hbm_bytes": 2 * V if block_size >= N else 3 * V
        * "traffic_reduction": unfused_hbm_bytes / fused_hbm_bytes
    """
    # TODO(Kata): 实现分块在线 FP32 Safe Softmax（尾部 -inf 填充）并返回输出张量及 HBM 流量统计
    raise NotImplementedError("TODO(Kata): implement block_tiled_fused_softmax")


def block_tiled_fused_rmsnorm(
    x: torch.Tensor,
    weight: torch.Tensor,
    *,
    eps: float = 1e-6,
    block_size: int = 64,
) -> tuple[torch.Tensor, dict]:
    """Block-tiled Fused RMSNorm with FP32 square-sum accumulation + HBM traffic ledger.

    Requirements:
      - Input x has shape [M, N], weight has shape [N].
      - Accumulate sum(x^2) in FP32 across column tiles of size `block_size`, compute
        rstd = rsqrt(sum_sq / N + eps), then multiply x * rstd * weight and cast back to x.dtype.
      - Return (out, stats) with:
        * "tensor_bytes": V = M * N * elem_bytes
        * "unfused_hbm_bytes": 7 * V + weight.nbytes
        * "fused_hbm_bytes": (2 * V if block_size >= N else 3 * V) + weight.nbytes
        * "traffic_reduction": unfused_hbm_bytes / fused_hbm_bytes
    """
    # TODO(Kata): 实现分块 FP32 累加的 Fused RMSNorm 并返回输出张量及 HBM 流量统计
    raise NotImplementedError("TODO(Kata): implement block_tiled_fused_rmsnorm")
