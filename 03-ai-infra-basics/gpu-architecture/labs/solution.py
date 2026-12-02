"""Stage 3 Lab (Reference Solution): GPU SM Occupancy, 128B Coalescing Counter & Tiling HBM Traffic."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class GPUArchSpec:
    name: str
    num_sms: int
    max_warps_per_sm: int
    max_blocks_per_sm: int
    regs_per_sm: int = 65536          # 256 KB = 65536 x 32-bit regs
    smem_bytes_per_sm: int = 167936   # e.g. A100 164 KiB
    warp_size: int = 32


def calculate_sm_occupancy(
    arch: GPUArchSpec,
    *,
    threads_per_block: int,
    regs_per_thread: int,
    smem_bytes_per_block: int,
) -> dict:
    """Compute active blocks/SM, active warps/SM, occupancy ratio, and limiting resource."""
    warps_per_block = math.ceil(threads_per_block / arch.warp_size)
    lim_blocks = arch.max_blocks_per_sm
    lim_warps = arch.max_warps_per_sm // warps_per_block
    lim_regs = arch.regs_per_sm // max(1, regs_per_thread * threads_per_block)
    lim_smem = (
        arch.smem_bytes_per_sm // smem_bytes_per_block
        if smem_bytes_per_block > 0
        else arch.max_blocks_per_sm
    )

    limits = {
        "max_blocks": lim_blocks,
        "warps": lim_warps,
        "registers": lim_regs,
        "shared_memory": lim_smem,
    }
    active_blocks = min(limits.values())
    active_warps = active_blocks * warps_per_block
    occupancy = active_warps / arch.max_warps_per_sm
    limiter = min(limits, key=lambda k: limits[k])
    return {
        "active_blocks_per_sm": active_blocks,
        "active_warps_per_sm": active_warps,
        "occupancy": occupancy,
        "limiter": limiter,
        "limits": limits,
    }


def count_warp_memory_transactions(
    byte_addresses: list[int],
    *,
    elem_bytes: int = 4,
    cache_line_bytes: int = 128,
    sector_bytes: int = 32,
) -> dict:
    """Count 128B cache-line & 32B sector transactions for a 32-thread warp load.

    Returns dict with:
      - requested_bytes: len(byte_addresses) * elem_bytes
      - cache_lines_128b: distinct 128B aligned lines touched
      - sectors_32b: distinct 32B aligned sectors touched
      - transferred_bytes: sectors_32b * sector_bytes
      - efficiency: requested_bytes / transferred_bytes
    """
    lines: set[int] = set()
    sectors: set[int] = set()
    for addr in byte_addresses:
        start = addr
        end = addr + elem_bytes - 1
        for line_id in range(start // cache_line_bytes, end // cache_line_bytes + 1):
            lines.add(line_id)
        for sec_id in range(start // sector_bytes, end // sector_bytes + 1):
            sectors.add(sec_id)

    requested = len(byte_addresses) * elem_bytes
    transferred = len(sectors) * sector_bytes
    efficiency = requested / max(1, transferred)
    return {
        "requested_bytes": requested,
        "cache_lines_128b": len(lines),
        "sectors_32b": len(sectors),
        "transferred_bytes": transferred,
        "efficiency": efficiency,
    }


def tiling_hbm_traffic_report(
    m: int,
    n: int,
    k: int,
    *,
    tile_size: int,
    elem_bytes: int = 4,
) -> dict:
    """Compare global HBM read traffic for naive scalar GEMM vs square `tile_size` SRAM-tiled GEMM.

    - Naive GEMM: each of M*N output elements reads K elements of A and K elements of B -> 2*M*N*K*elem_bytes.
    - Tiled GEMM (BM=BN=BK=tile_size): each output tile loads (M/T)*(N/T) blocks, each loading K/T tiles
      of A (T*T) and B (T*T) -> total reads = (M*K*(N/T) + K*N*(M/T))*elem_bytes = (2*M*N*K/T)*elem_bytes.
      (Uses exact ceil(N/T) and ceil(M/T) for non-divisible shapes.)
    """
    naive_read_bytes = 2 * m * n * k * elem_bytes
    tiles_m = math.ceil(m / tile_size)
    tiles_n = math.ceil(n / tile_size)
    # Each column of output tiles re-reads A once; each row of output tiles re-reads B once
    tiled_read_bytes = (tiles_n * m * k + tiles_m * k * n) * elem_bytes
    reduction_factor = naive_read_bytes / max(1, tiled_read_bytes)
    return {
        "naive_read_bytes": naive_read_bytes,
        "tiled_read_bytes": tiled_read_bytes,
        "reduction_factor": reduction_factor,
    }


def littles_law_bytes_in_flight(hbm_bw_gb_s: float, hbm_latency_ns: float, num_sms: int) -> dict:
    """Little's Law: total bytes in flight = BW * Latency, plus per-SM bytes and 128B transactions."""
    total_bytes = hbm_bw_gb_s * hbm_latency_ns  # (1e9 B/s) * (1e-9 s) = B
    per_sm_bytes = total_bytes / num_sms
    txns_per_sm = math.ceil(per_sm_bytes / 128.0)
    return {
        "total_bytes_in_flight": total_bytes,
        "bytes_per_sm": per_sm_bytes,
        "transactions_128b_per_sm": txns_per_sm,
    }
