"""Stage 4 Lab (Kata Exercise): Shared-Memory Tiled GEMM, 32-Bank Conflict Counter & Tree Reduction.

运行验证：
  python scripts/run-labs.py --node cuda-gemm-opt --mode exercise
核对参考答案：
  python scripts/run-labs.py --node cuda-gemm-opt --mode solution
"""

from __future__ import annotations

import torch


def tiled_gemm_forward(
    a: torch.Tensor,
    b: torch.Tensor,
    *,
    block_m: int = 16,
    block_n: int = 16,
    block_k: int = 16,
) -> tuple[torch.Tensor, dict]:
    """Explicit Shared-Memory Tiled GEMM (C = A @ B) with boundary guards & global-read counter.

    Requirements:
      - Support arbitrary M, N, K (not necessarily multiples of block_m/block_n/block_k).
      - Loop outer tiles (i0, j0) and inner K tiles k0; accumulate in FP32 and cast back to a.dtype.
      - Track total elements loaded from global memory (`tiled_global_elems_read`), compare with
        naive scalar GEMM (`naive_global_elems_read = 2 * M * N * K`), and return `(C, stats)`
        with keys: "naive_global_elems_read", "tiled_global_elems_read", "reuse_factor", "smem_tiles_loaded".
    """
    # TODO(Kata): 实现支持任意边界的 3D 分块 Shared-Memory Tiled GEMM 并统计全局访存复用倍数
    raise NotImplementedError("TODO(Kata): implement tiled_gemm_forward")


def count_smem_bank_conflicts(word_addresses: list[int], *, num_banks: int = 32) -> dict:
    """Count Shared Memory bank conflict degree for a 32-thread warp access.

    Hardware rules (32 banks, 4-byte word stride):
      - `bank = word_addr % num_banks`.
      - Identical word addresses hitting the same bank use hardware broadcast (count as 1 unique word!).
      - `max_way` = max number of DISTINCT word addresses mapped to any single bank.
      - Return dict: {"max_way", "conflict_free" (max_way <= 1), "extra_serialized_txns" (max(0, max_way-1)), "active_banks"}.
    """
    # TODO(Kata): 按 bank = word_addr % num_banks 统计每个 Bank 命中的唯一字地址数（注意广播不算冲突）
    raise NotImplementedError("TODO(Kata): implement count_smem_bank_conflicts")


def analyze_smem_column_access(tile_rows: int = 32, tile_cols: int = 32, *, col_padding: int = 0) -> dict:
    """Analyze bank conflicts when 32 threads read column 0 (`smem[tx][0]`) of a [tile_rows][tile_cols + col_padding] tile.

    Must return count_smem_bank_conflicts(...) plus key `"stride": tile_cols + col_padding`.
    """
    # TODO(Kata): 构造列访问字偏移 [tx * (tile_cols + col_padding) for tx in range(min(32, tile_rows))] 并调用冲突统计
    raise NotImplementedError("TODO(Kata): implement analyze_smem_column_access")


def parallel_tree_reduce_sum(values: list[float]) -> tuple[float, int]:
    """Simulate sequential-addressing parallel tree reduction returning (total_sum, num_tree_steps).

    Pad to next power-of-2 with 0.0, halve stride `s = size // 2, size // 4, ..., 1`,
    summing `buf[tid] += buf[tid + s]` for `tid in range(s)`.
    """
    # TODO(Kata): 实现顺序寻址并行树形归约，返回 (总和, 树形归约步数 ceil(log2(N)))
    raise NotImplementedError("TODO(Kata): implement parallel_tree_reduce_sum")
