"""Stage 4 Fault-Injection Drills: 32-Way Shared Memory Bank Conflict & Missing Tile Bounds."""

from __future__ import annotations

import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import analyze_smem_column_access, tiled_gemm_forward


def drill_1_32way_smem_bank_conflict_vs_plus1_padding() -> None:
    """Fault 1: Unpadded __shared__ float tile[32][32] suffers worst-case 32-way bank conflict on column reads."""
    print("=== Drill 1: 未加 +1 Padding 导致 Shared Memory 列读取 32-way Bank Conflict ===")
    naive = analyze_smem_column_access(tile_rows=32, tile_cols=32, col_padding=0)
    padded = analyze_smem_column_access(tile_rows=32, tile_cols=32, col_padding=1)

    print(f"  [tile[32][32] 无 Padding] stride={naive['stride']} -> max_way={naive['max_way']:>2}-way 冲突 | 额外串行事务={naive['extra_serialized_txns']} (带宽跌至 1/32!)")
    print(f"  [tile[32][33] +1 Padding] stride={padded['stride']} -> max_way={padded['max_way']:>2}-way (无冲突!) | active_banks={padded['active_banks']}/32")
    assert naive["max_way"] == 32 and not naive["conflict_free"]
    assert padded["max_way"] == 1 and padded["conflict_free"]
    print("  [根治] 声明 tile[32][33]（gcd(33,32)=1）或使用 CUTLASS XOR Swizzle 彻底打散 Bank 映射。\n")


def drill_2_forgetting_tile_zero_guard_corrupts_tail_gemm() -> None:
    """Fault 2: Reading garbage into unguarded tail tiles on non-multiple K silently corrupts C."""
    print("=== Drill 2: 非整除尺寸分块 GEMM 漏写越界零填充守卫导致末尾块输出污染 ===")
    torch.manual_seed(0)
    m, k, n = 20, 22, 18  # Not multiples of block_k=16!
    a = torch.randn(m, k)
    b = torch.randn(k, n)
    ref, _ = tiled_gemm_forward(a, b, block_m=16, block_n=16, block_k=16)

    # Simulate dirty shared memory buffer where out-of-bounds K lanes retain garbage 10.0 instead of 0.0
    a_dirty = torch.cat([a, torch.full((m, 10), 10.0)], dim=1)
    b_dirty = torch.cat([b, torch.full((10, n), 10.0)], dim=0)
    bad_c, _ = tiled_gemm_forward(a_dirty, b_dirty, block_m=16, block_n=16, block_k=16)
    err = (bad_c - ref).abs().max().item()

    print(f"  正确边界守卫 max_err vs A@B = {(ref - a @ b).abs().max().item():.2e}")
    print(f"  越界槽位未填 0.0 导致误差   = {err:.1f} (脏 Shared Memory 垃圾值混入内积!)")
    assert (ref - a @ b).abs().max().item() < 1e-4
    assert err > 500.0
    print("  [根治] 协作加载瓦片时用条件三目运算符对越界位显式写 0.0，切忌把 __syncthreads() 放进 if 分支。\n")


if __name__ == "__main__":
    drill_1_32way_smem_bank_conflict_vs_plus1_padding()
    drill_2_forgetting_tile_zero_guard_corrupts_tail_gemm()
    print("All CUDA GEMM Opt fault drills completed cleanly.")
