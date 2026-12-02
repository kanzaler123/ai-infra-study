"""Stage 3 Lab (Kata Exercise): GPU SM Occupancy, 128B Coalescing Counter & Tiling HBM Traffic.

运行验证：
  python scripts/run-labs.py --node gpu-architecture --mode exercise
核对参考答案：
  python scripts/run-labs.py --node gpu-architecture --mode solution
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class GPUArchSpec:
    name: str
    num_sms: int
    max_warps_per_sm: int
    max_blocks_per_sm: int
    regs_per_sm: int = 65536
    smem_bytes_per_sm: int = 167936
    warp_size: int = 32


def calculate_sm_occupancy(
    arch: GPUArchSpec,
    *,
    threads_per_block: int,
    regs_per_thread: int,
    smem_bytes_per_block: int,
) -> dict:
    """Compute active blocks/SM, active warps/SM, occupancy ratio, and limiting resource.

    Four hardware constraints per SM:
      - "max_blocks": arch.max_blocks_per_sm
      - "warps": arch.max_warps_per_sm // ceil(threads_per_block / arch.warp_size)
      - "registers": arch.regs_per_sm // max(1, regs_per_thread * threads_per_block)
      - "shared_memory": arch.smem_bytes_per_sm // smem_bytes_per_block (or max_blocks_per_sm if 0)

    Return dict with keys:
      "active_blocks_per_sm", "active_warps_per_sm", "occupancy", "limiter", "limits".
    """
    # TODO(Kata): 按四项硬件约束取短板最小值，返回活跃 Block/Warp 数、Occupancy 与瓶颈资源名称
    raise NotImplementedError("TODO(Kata): implement calculate_sm_occupancy")


def count_warp_memory_transactions(
    byte_addresses: list[int],
    *,
    elem_bytes: int = 4,
    cache_line_bytes: int = 128,
    sector_bytes: int = 32,
) -> dict:
    """Count distinct 128B cache lines and 32B sectors touched by a warp's byte addresses.

    For each address `addr` covering `[addr, addr + elem_bytes - 1]`, collect all touched
    128B cache-line indices (`pos // cache_line_bytes`) and 32B sector indices (`pos // sector_bytes`).
    Return dict with:
      "requested_bytes", "cache_lines_128b", "sectors_32b", "transferred_bytes", "efficiency".
    """
    # TODO(Kata): 统计 Warp 内全部线程命中的不同 128B Cache Line 与 32B Sector 数量及带宽利用率
    raise NotImplementedError("TODO(Kata): implement count_warp_memory_transactions")


def tiling_hbm_traffic_report(
    m: int,
    n: int,
    k: int,
    *,
    tile_size: int,
    elem_bytes: int = 4,
) -> dict:
    """Compare global HBM read bytes for naive scalar GEMM vs square `tile_size` SRAM-tiled GEMM.

    - Naive GEMM reads 2 * M * N * K * elem_bytes.
    - Tiled GEMM with ceil(M/T) x ceil(N/T) output tiles reads (ceil(N/T)*M*K + ceil(M/T)*K*N) * elem_bytes.
    Return dict with: "naive_read_bytes", "tiled_read_bytes", "reduction_factor".
    """
    # TODO(Kata): 核算 Naive GEMM vs 分块 SRAM Tiled GEMM 的 HBM 读字节数与流量缩减倍数
    raise NotImplementedError("TODO(Kata): implement tiling_hbm_traffic_report")


def littles_law_bytes_in_flight(hbm_bw_gb_s: float, hbm_latency_ns: float, num_sms: int) -> dict:
    """Little's Law: compute total bytes in flight, per-SM bytes, and ceil(per_sm_bytes / 128) transactions."""
    # TODO(Kata): 用 Little's Law (BW * Latency) 推算全卡与单 SM 在途字节数及所需 128B 并发事务数
    raise NotImplementedError("TODO(Kata): implement littles_law_bytes_in_flight")
