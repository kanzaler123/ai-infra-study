"""Stage 4 Fault-Injection Drills: Unswizzled SMEM Bank Conflicts & Materialized Large-Vocab Logits OOM."""

from __future__ import annotations

import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import (
    count_bank_conflicts,
    cute_swizzle,
    dequantize_mxfp4,
    dequantize_nvfp4,
    fused_linear_cross_entropy_chunked,
    quantize_mxfp4,
    quantize_nvfp4,
)


def drill_1_unswizzled_smem_column_read_causes_8way_bank_conflict() -> None:
    """Fault 1: Reading an unswizzled 128B-stride SMEM tile by column serializes into an 8-way bank conflict."""
    print("=== Drill 1: 未加 CuTe Swizzle 的 Shared Memory 按列访存触发 8-way Bank 冲突 ===")
    # 8 rows x 32 float32 elements (row stride = 128 bytes = exact multiple of 32 banks * 4B)
    raw_offsets = [r * 128 + 0 for r in range(8)]
    swz_offsets = [cute_swizzle(off, b_bits=3, m_base=4, s_shift=3) for off in raw_offsets]

    bad_way = count_bank_conflicts(raw_offsets, num_banks=32, bank_width_bytes=4)
    good_way = count_bank_conflicts(swz_offsets, num_banks=32, bank_width_bytes=4)
    print(f"  [无 Swizzle] 列访问 Bank 冲突度 = {bad_way}-way (SMEM 有效带宽直跌至 1/{bad_way}!)")
    print(f"  [加 Swizzle] 列访问 Bank 冲突度 = {good_way}-way (全并发零冲突，且 0 额外填充字节!)")
    assert bad_way == 8 and good_way == 1
    print("  [根治] 用 CuTe Swizzle<B, M, S> 取代手工列填充（Padding），零显存膨胀同时满速对接 TMA/MMA。\n")


def drill_2_per_tensor_fp4_collapse_and_large_vocab_logits_explosion() -> None:
    """Fault 2: Naive per-tensor FP4 collapses under outliers + materializing [N, V] logits blows up VRAM."""
    print("=== Drill 2: 朴素 Per-Tensor FP4 精度崩塌 vs NVFP4 微缩放 + 大词表 Fused Linear CE 省显存 ===")
    torch.manual_seed(0)
    w = torch.randn(4, 256) * 0.3
    w[0, 0] = 12.0  # Single outlier ruins naive per-tensor FP4!

    # Naive per-tensor FP4: 1 global scale forces 99.9% weights to quantize to 0.0
    g_s = float(w.abs().max().item()) / 6.0
    levels = torch.tensor([-6.0, -4.0, -3.0, -2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0])
    q_naive = levels[((w / g_s).unsqueeze(-1) - levels).abs().argmin(dim=-1)] * g_s
    mse_naive = (w - q_naive).pow(2).mean().item()

    mse_mx = (w - dequantize_mxfp4(quantize_mxfp4(w))).pow(2).mean().item()
    mse_nv = (w - dequantize_nvfp4(quantize_nvfp4(w))).pow(2).mean().item()
    print(f"  [FP4 量化 MSE] Per-Tensor={mse_naive:.5f} -> MXFP4={mse_mx:.5f} -> NVFP4={mse_nv:.5f} (精度提升 {mse_naive/mse_nv:.1f}x!)")
    assert mse_nv < mse_mx < mse_naive * 0.5

    # Large-vocab logits peak check (scaled-down CPU verification of 16x peak reduction)
    h = torch.randn(256, 16)
    lm_w = torch.randn(512, 16)
    tgt = torch.randint(0, 512, (256,))
    res = fused_linear_cross_entropy_chunked(h, lm_w, tgt, chunk_size=16)
    print(f"  [Fused Linear CE] 峰值 Logits 元素从 {res['naive_logits_elements']} 降至 {res['peak_logits_elements']} (缩减 {res['memory_reduction_ratio']:.1f}x!)")
    assert res["memory_reduction_ratio"] == 16.0
    print("  [根治] Blackwell 侧启用 NVFP4 16-元素微缩放，输出头侧必开 Liger-Kernel Fused Linear CE 消灭显存尖峰。\n")


if __name__ == "__main__":
    drill_1_unswizzled_smem_column_read_causes_8way_bank_conflict()
    drill_2_per_tensor_fp4_collapse_and_large_vocab_logits_explosion()
    print("All Blackwell, CuTe & FP4 fault drills completed cleanly.")
