"""Stage 3 Fault-Injection Drills: Triton Mask Padding & Low-Precision Accumulation Bugs."""

from __future__ import annotations

import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import block_tiled_fused_rmsnorm, block_tiled_fused_softmax


def drill_1_softmax_zero_padding_corrupts_all_negative_row() -> None:
    """Fault 1: Using tl.load(..., other=0.0) instead of -inf corrupts Softmax on all-negative rows."""
    print("=== Drill 1: Triton Softmax 越界 mask 误填 other=0.0 污染全负数行 ===")
    # Row has N=5 elements, all strongly negative; Triton pads to next_power_of_2(5) = 8
    x = torch.tensor([[-5.0, -6.0, -7.0, -8.0, -9.0]], dtype=torch.float32)
    ref, _ = block_tiled_fused_softmax(x, block_size=8)

    # Buggy Triton kernel pads 3 tail slots with 0.0 instead of -inf!
    padded_buggy = torch.cat([x[0], torch.zeros(3)], dim=0)
    m_buggy = padded_buggy.max()  # 0.0 instead of -5.0!
    num_buggy = torch.exp(padded_buggy - m_buggy)
    # Tail slots contribute exp(0)=1.0 each (total +3.0) to denominator!
    out_buggy = (num_buggy / num_buggy.sum())[:5]

    print(f"  [正确 other=-inf] sum(probs) = {ref.sum().item():.6f} | probs = {[round(v, 4) for v in ref[0].tolist()]}")
    print(f"  [错误 other=0.0 ] sum(probs) = {out_buggy.sum().item():.6f} | probs = {[round(v, 5) for v in out_buggy.tolist()]} (概率和跌至 0.3%!)")
    assert abs(ref.sum().item() - 1.0) < 1e-6
    assert out_buggy.sum().item() < 0.02
    print("  [根治] Softmax / LogSumExp 的 tl.load 掩码越界默认值必须为 -float('inf')，使 exp(-inf)=0。\n")


def drill_2_fp16_rmsnorm_square_overflow_nan() -> None:
    """Fault 2: Accumulating x*x directly in FP16 overflows to inf/NaN when |x| > 256 (or sum > 65504)."""
    print("=== Drill 2: FP16 下未转 FP32 直接算 RMSNorm 平方和触发 inf -> 0/NaN 崩塌 ===")
    torch.manual_seed(0)
    # Realistic LLM hidden activation with outlier ~300.0 (exceeds sqrt(65504)=255.9!)
    x = torch.randn(4, 1024, dtype=torch.float16)
    x[0, 17] = 300.0
    w = torch.ones(1024, dtype=torch.float16)

    good, _ = block_tiled_fused_rmsnorm(x, w, eps=1e-6, block_size=256)
    # Buggy pure-FP16 RMSNorm (no .to(tl.float32)):
    bad_sq = (x * x).mean(dim=-1, keepdim=True)  # 300^2 = 90000 -> FP16 inf!
    bad = x * torch.rsqrt(bad_sq + torch.tensor(1e-6, dtype=torch.float16)) * w

    print(f"  [FP32 片上累加] row 0 finite={torch.isfinite(good[0]).all().item()} | max_abs={good[0].abs().max().item():.2f}")
    print(f"  [纯 FP16 累加 ] row 0 mean(x^2)={bad_sq[0].item()} | row 0 all-zero/NaN={not torch.isfinite(bad[0]).all().item() or bad[0].abs().max().item() == 0.0}")
    assert torch.isfinite(good).all()
    assert torch.isinf(bad_sq[0]).item() and (torch.isnan(bad[0]).any().item() or bad[0].abs().max().item() == 0.0)
    print("  [根治] tl.load 后立即 .to(tl.float32)，所有归约与 rsqrt/exp 在 FP32 寄存器完成，tl.store 前再转回。\n")


if __name__ == "__main__":
    drill_1_softmax_zero_padding_corrupts_all_negative_row()
    drill_2_fp16_rmsnorm_square_overflow_nan()
    print("All Triton Kernel Fusion fault drills completed cleanly.")
