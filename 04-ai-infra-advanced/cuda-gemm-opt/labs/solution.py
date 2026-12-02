"""Stage 4 Lab (Reference Solution): Shared-Memory Tiled GEMM, 32-Bank Conflict Counter & Tree Reduction."""

from __future__ import annotations

import math
from collections import Counter
import torch


def tiled_gemm_forward(
    a: torch.Tensor,
    b: torch.Tensor,
    *,
    block_m: int = 16,
    block_n: int = 16,
    block_k: int = 16,
) -> tuple[torch.Tensor, dict]:
    """Explicit Shared-Memory Tiled GEMM (C = A @ B) with boundary guards & SMEM/HBM traffic counter."""
    assert a.ndim == 2 and b.ndim == 2 and a.shape[1] == b.shape[0]
    m, k = a.shape
    _, n = b.shape
    c = torch.zeros((m, n), dtype=torch.float32, device=a.device)

    global_elems_read = 0
    smem_tiles_loaded = 0

    for i0 in range(0, m, block_m):
        i1 = min(m, i0 + block_m)
        for j0 in range(0, n, block_n):
            j1 = min(n, j0 + block_n)
            acc = torch.zeros((i1 - i0, j1 - j0), dtype=torch.float32, device=a.device)
            for k0 in range(0, k, block_k):
                k1 = min(k, k0 + block_k)
                # Collaboratively load As [bm, bk] and Bs [bk, bn] into on-chip Shared Memory
                as_tile = a[i0:i1, k0:k1].float()
                bs_tile = b[k0:k1, j0:j1].float()
                global_elems_read += as_tile.numel() + bs_tile.numel()
                smem_tiles_loaded += 2
                acc = acc + (as_tile @ bs_tile)
            c[i0:i1, j0:j1] = acc

    naive_elems_read = 2 * m * n * k
    stats = {
        "naive_global_elems_read": naive_elems_read,
        "tiled_global_elems_read": global_elems_read,
        "reuse_factor": naive_elems_read / max(1, global_elems_read),
        "smem_tiles_loaded": smem_tiles_loaded,
    }
    return c.to(a.dtype), stats


def count_smem_bank_conflicts(word_addresses: list[int], *, num_banks: int = 32) -> dict:
    """Count Shared Memory bank conflict degree for a 32-thread warp access.

    Each address is a 32-bit word index (byte_addr // 4).
    Hardware rule:
      - Threads accessing the SAME word address in the same bank broadcast in 1 transaction (no conflict!).
      - Distinct word addresses mapping to the SAME bank serialize; max distinct addresses per bank
        is the conflict way (`max_way`: 1 = conflict-free, 32 = worst-case 32-way conflict).
    """
    bank_to_distinct_words: dict[int, set[int]] = {}
    for w in word_addresses:
        bank = w % num_banks
        bank_to_distinct_words.setdefault(bank, set()).add(w)

    max_way = max((len(words) for words in bank_to_distinct_words.values()), default=0)
    extra_serialized_txns = max(0, max_way - 1)
    return {
        "max_way": max_way,
        "conflict_free": max_way <= 1,
        "extra_serialized_txns": extra_serialized_txns,
        "active_banks": len(bank_to_distinct_words),
    }


def analyze_smem_column_access(tile_rows: int = 32, tile_cols: int = 32, *, col_padding: int = 0) -> dict:
    """Analyze bank conflicts when 32 threads read column 0 (`smem[tx][0]`) of a [tile_rows][tile_cols + col_padding] tile."""
    stride = tile_cols + col_padding
    word_addrs = [tx * stride for tx in range(min(32, tile_rows))]
    res = count_smem_bank_conflicts(word_addrs, num_banks=32)
    res["stride"] = stride
    return res


def parallel_tree_reduce_sum(values: list[float]) -> tuple[float, int]:
    """Simulate sequential-addressing parallel tree reduction (eliminating warp divergence & bank conflicts).

    Returns (reduced_sum, num_tree_steps) where num_tree_steps = ceil(log2(len(values))).
    """
    if not values:
        return 0.0, 0
    n = len(values)
    # Pad to next power of 2 with identity element 0.0
    size = 1 << (n - 1).bit_length()
    buf = [float(v) for v in values] + [0.0] * (size - n)
    steps = 0
    s = size // 2
    while s > 0:
        # Sequential addressing: threads 0..s-1 add buf[tid + s] into buf[tid]
        for tid in range(s):
            buf[tid] += buf[tid + s]
        steps += 1
        s //= 2
    return buf[0], steps
