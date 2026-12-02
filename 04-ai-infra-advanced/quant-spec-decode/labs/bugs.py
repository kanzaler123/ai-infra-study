"""Stage 4 Fault-Injection Drills: Naive Rejection Resampling Bias & Outlier Quantization Collapse."""

from __future__ import annotations

import sys
from pathlib import Path
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import (
    awq_salient_channel_scale,
    dequantize_per_group_int4,
    quantize_per_group_int4,
    speculative_modified_rejection_sample,
)


def drill_1_resampling_from_p_instead_of_residual_breaks_losslessness() -> None:
    """Fault 1: Resampling rejected tokens directly from `p` instead of `norm(max(0, p-q))` biases output!"""
    print("=== Drill 1: 拒绝后直接从原分布 p（而非残差 norm(max(0, p-q))）重采样破坏无损性 ===")
    torch.manual_seed(0)
    p = F.softmax(torch.tensor([2.0, 1.0, 0.2, -0.5, -1.0, -2.0]), dim=-1)
    q = F.softmax(torch.tensor([0.3, 2.2, 0.1, 0.4, -0.5, -1.0]), dim=-1)

    good = speculative_modified_rejection_sample(p, q, n_samples=150_000, seed=42)

    # Buggy: resample rejected tokens from raw p instead of norm(max(0, p - q))!
    gen = torch.Generator().manual_seed(42)
    x = torch.multinomial(q, num_samples=150_000, replacement=True, generator=gen)
    acc = torch.rand(150_000, generator=gen) < torch.clamp(p[x] / q[x], max=1.0)
    bad_out = x.clone()
    n_rej = int((~acc).sum().item())
    bad_out[~acc] = torch.multinomial(p, num_samples=n_rej, replacement=True, generator=gen)  # BUG!
    bad_emp = torch.bincount(bad_out, minlength=p.numel()).float() / 150_000
    bad_tvd = 0.5 * (bad_emp - p).abs().sum().item()

    print(f"  [正确残差分布 p'] TVD vs Target p = {good['tvd']:.5f} (严格无损!)")
    print(f"  [错误直接采原 p ] TVD vs Target p = {bad_tvd:.5f} (分布严重偏移，高频词被二次过采!)")
    assert good["tvd"] < 0.01
    assert bad_tvd > 0.08
    print("  [根治] 被拒绝后必须从残差分布 norm(max(0, p - q)) 补采，确保 min(p,q) + max(0,p-q) == p。\n")


def drill_2_activation_outlier_destroys_naive_int4_saved_by_awq() -> None:
    """Fault 2: A 100x activation outlier channel blows up output MSE under naive INT4 unless AWQ scales it."""
    print("=== Drill 2: 激活离群通道放大朴素 INT4 误差，AWQ 显著通道保护力挽狂澜 ===")
    torch.manual_seed(7)
    b, k, n = 16, 64, 64
    x = torch.randn(b, k) * 0.5
    x[:, 3] *= 80.0  # Salient outlier channel (Dettmers LLM.int8 phenomenon!)
    w = torch.randn(k, n) * 0.2
    y_ref = x @ w

    # Naive INT4 quantization on W^T (per-group across K=64)
    q_n, s_n, z_n = quantize_per_group_int4(w.T, group_size=64, symmetric=True)
    w_naive = dequantize_per_group_int4(q_n, s_n, z_n).T
    mse_naive = ((x @ w_naive) - y_ref).pow(2).mean().item()

    # AWQ salient-channel scaling before INT4 quantization
    x_s, w_s, _ = awq_salient_channel_scale(x, w, alpha=0.5)
    q_a, s_a, z_a = quantize_per_group_int4(w_s.T, group_size=64, symmetric=True)
    w_awq = dequantize_per_group_int4(q_a, s_a, z_a).T
    mse_awq = ((x_s @ w_awq) - y_ref).pow(2).mean().item()

    print(f"  [朴素 INT4 量化] 输出 MSE = {mse_naive:.5f} (离群通道权重舍入误差被 80x 激活放大!)")
    print(f"  [AWQ  通道缩放 ] 输出 MSE = {mse_awq:.5f} (误差骤降 {mse_naive / max(mse_awq, 1e-12):.1f}x!)")
    assert mse_awq < mse_naive * 0.25
    print("  [根治] 用少量校准集统计激活幅值，通过 diag(s) 放大显著通道权重，再将 diag(s)^-1 融入前层 LayerNorm。\n")


if __name__ == "__main__":
    drill_1_resampling_from_p_instead_of_residual_breaks_losslessness()
    drill_2_activation_outlier_destroys_naive_int4_saved_by_awq()
    print("All Quantization & Speculative Decoding fault drills completed cleanly.")
