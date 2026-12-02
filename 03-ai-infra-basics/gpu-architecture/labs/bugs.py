"""Stage 3 Fault-Injection Drills: GPU Register Occupancy Cliff & Uncoalesced Strided Memory."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import GPUArchSpec, calculate_sm_occupancy, count_warp_memory_transactions


def drill_1_register_bloat_occupancy_cliff() -> None:
    """Fault 1: Increasing regs_per_thread from 32 to 128 slashes SM occupancy from 100% to 25%."""
    print("=== Drill 1: 单线程寄存器膨胀引发 SM Occupancy 断崖式暴跌 ===")
    a100 = GPUArchSpec("A100", num_sms=108, max_warps_per_sm=64, max_blocks_per_sm=32)
    lean = calculate_sm_occupancy(a100, threads_per_block=256, regs_per_thread=32, smem_bytes_per_block=16384)
    bloated = calculate_sm_occupancy(a100, threads_per_block=256, regs_per_thread=128, smem_bytes_per_block=16384)

    print(f"  [32 regs/thread ] active_warps={lean['active_warps_per_sm']:>2}/64 | occupancy={lean['occupancy']*100:5.1f}% | limiter={lean['limiter']}")
    print(f"  [128 regs/thread] active_warps={bloated['active_warps_per_sm']:>2}/64 | occupancy={bloated['occupancy']*100:5.1f}% | limiter={bloated['limiter']}")
    assert lean["occupancy"] == 1.0
    assert bloated["occupancy"] == 0.25 and bloated["limiter"] == "registers"
    print("  [根治] 用 --ptxas-options=-v / ncu 检查每线程寄存器数；带宽受限算子需控寄存器保延迟隐藏。\n")


def drill_2_strided_access_destroys_hbm_bandwidth() -> None:
    """Fault 2: Column-strided warp access turns 1 coalesced 128B load into 32 separate transactions (12.5% eff)."""
    print("=== Drill 2: 跨步访存破坏 128B 合并事务导致有效带宽暴跌 8x ===")
    coalesced_addrs = [tid * 4 for tid in range(32)]
    strided_addrs = [tid * 4096 * 4 for tid in range(32)]  # Row stride = 4096 floats

    good = count_warp_memory_transactions(coalesced_addrs, elem_bytes=4)
    bad = count_warp_memory_transactions(strided_addrs, elem_bytes=4)
    print(f"  [连续合并访存] 128B lines={good['cache_lines_128b']:>2} | 32B sectors={good['sectors_32b']:>2} | eff={good['efficiency']*100:5.1f}%")
    print(f"  [跨行步长访存] 128B lines={bad['cache_lines_128b']:>2} | 32B sectors={bad['sectors_32b']:>2} | eff={bad['efficiency']*100:5.1f}% (7/8 带宽纯浪费!)")
    assert good["cache_lines_128b"] == 1 and abs(good["efficiency"] - 1.0) < 1e-9
    assert bad["cache_lines_128b"] == 32 and abs(bad["efficiency"] - 0.125) < 1e-9
    print("  [根治] 永远让 threadIdx.x (lane_id) 映射最内层连续内存维，或先协作转置进 Shared Memory。\n")


if __name__ == "__main__":
    drill_1_register_bloat_occupancy_cliff()
    drill_2_strided_access_destroys_hbm_bandwidth()
    print("All GPU Architecture fault drills completed cleanly.")
