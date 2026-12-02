"""Stage 4 Lab (Kata Exercise): Per-Group INT4 Quantization, AWQ Scaling & Lossless Speculative Decoding.

运行验证：
  python scripts/run-labs.py --node quant-spec-decode --mode exercise
核对参考答案：
  python scripts/run-labs.py --node quant-spec-decode --mode solution
"""

from __future__ import annotations

import torch


def quantize_per_group_int4(
    w: torch.Tensor,
    *,
    group_size: int = 32,
    symmetric: bool = True,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Per-group INT4 quantization along the last dimension of a 2D weight tensor [out, in].

    - Reshape w to [out, in // group_size, group_size].
    - Symmetric INT4:  scales = max(|g|)/7 (clamped >= 1e-8), zeros = 0, q = clip(round(g/scales), -7, 7) (int8).
    - Asymmetric INT4: scales = (g_max - g_min)/15 (clamped >= 1e-8), zeros = -g_min / scales,
                       q = clip(round((g - g_min) / scales), 0, 15) (int8) so scales*(q - zeros) == scales*q + g_min.
    Return `(q, scales, zeros)`.
    """
    # TODO(Kata): 实现对称/非对称 Per-Group INT4 量化，返回 (q, scales, zeros)
    raise NotImplementedError("TODO(Kata): implement quantize_per_group_int4")


def dequantize_per_group_int4(
    q: torch.Tensor,
    scales: torch.Tensor,
    zeros: torch.Tensor,
) -> torch.Tensor:
    """Reconstruct FP32 weight matrix [out, in] via `scales * (q.float() - zeros)`."""
    # TODO(Kata): 按 scales * (q - zeros) 反量化并还原二维矩阵形状 [out, in]
    raise NotImplementedError("TODO(Kata): implement dequantize_per_group_int4")


def awq_salient_channel_scale(
    x: torch.Tensor,
    w: torch.Tensor,
    *,
    alpha: float = 0.5,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """AWQ activation-aware channel scaling: Y = X @ W = (X / s) @ (s * W).

    Compute `s = mean(|X|, dim=0).clamp_min(1e-6) ** alpha` and return `(x / s, w * s[:, None], s)`.
    """
    # TODO(Kata): 计算按激活幅值驱动的逐通道缩放因子 s，返回等价变换后的 (x_scaled, w_scaled, s)
    raise NotImplementedError("TODO(Kata): implement awq_salient_channel_scale")


def speculative_modified_rejection_sample(
    p: torch.Tensor,
    q: torch.Tensor,
    *,
    n_samples: int = 120_000,
    seed: int = 0,
) -> dict:
    """Monte-Carlo verification of Modified Rejection Sampling (Leviathan et al.).

    1. Sample proposals x ~ q (`torch.multinomial`).
    2. Accept with probability min(1, p[x] / q[x]).
    3. For rejected samples, resample from normalized residual `max(0, p - q)`.
    Return dict with: "empirical_p", "tvd" (0.5 * |emp_p - p|.sum()), "empirical_accept_rate", "theory_accept_rate".
    """
    # TODO(Kata): 实现投机解码修改版拒绝采样并验证经验分布与目标分布 p 的 TVD 趋近于 0
    raise NotImplementedError("TODO(Kata): implement speculative_modified_rejection_sample")


def speculative_expected_speedup(alpha: float, gamma: int, draft_cost_ratio: float) -> dict:
    """Exact expected tokens `(1 - alpha^(gamma+1)) / (1 - alpha)` and speedup `/ (1 + gamma * c)`."""
    # TODO(Kata): 计算投机解码每轮期望产出 Token 数与理论端到端加速比
    raise NotImplementedError("TODO(Kata): implement speculative_expected_speedup")
