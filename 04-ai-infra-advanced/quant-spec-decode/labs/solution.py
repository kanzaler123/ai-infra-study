"""Stage 4 Lab (Reference Solution): Per-Group INT4 Quantization, AWQ Scaling & Lossless Speculative Decoding."""

from __future__ import annotations

import torch


def quantize_per_group_int4(
    w: torch.Tensor,
    *,
    group_size: int = 32,
    symmetric: bool = True,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Per-group INT4 quantization along the last dimension of a 2D weight tensor [out, in].

    - Symmetric INT4:  q in [-7, 7], scale = max(|g|) / 7, zero = 0
    - Asymmetric INT4: q in [0, 15], scale = (g_max - g_min) / 15, zero = round(-g_min / scale)
    Returns `(q, scales, zeros)` where `q` has shape [out, num_groups, group_size] (int8)
    and `scales`, `zeros` have shape [out, num_groups, 1].
    """
    assert w.ndim == 2 and w.shape[1] % group_size == 0
    rows, cols = w.shape
    num_groups = cols // group_size
    g = w.float().reshape(rows, num_groups, group_size)

    if symmetric:
        max_abs = g.abs().amax(dim=-1, keepdim=True)
        scales = (max_abs / 7.0).clamp_min(1e-8)
        zeros = torch.zeros_like(scales)
        q = torch.clamp(torch.round(g / scales), -7, 7).to(torch.int8)
    else:
        g_min = g.amin(dim=-1, keepdim=True)
        g_max = g.amax(dim=-1, keepdim=True)
        scales = ((g_max - g_min) / 15.0).clamp_min(1e-8)
        zeros = -g_min / scales
        q = torch.clamp(torch.round((g - g_min) / scales), 0, 15).to(torch.int8)

    return q, scales, zeros


def dequantize_per_group_int4(
    q: torch.Tensor,
    scales: torch.Tensor,
    zeros: torch.Tensor,
) -> torch.Tensor:
    """Reconstruct FP32 weight matrix [out, in] from per-group INT4 (q, scales, zeros)."""
    w_hat = scales * (q.float() - zeros)
    return w_hat.reshape(q.shape[0], -1)


def awq_salient_channel_scale(
    x: torch.Tensor,
    w: torch.Tensor,
    *,
    alpha: float = 0.5,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """AWQ activation-aware channel scaling: Y = X @ W = (X * diag(s)^-1) @ (diag(s) * W).

    Args:
        x: Activation matrix [B, K]
        w: Weight matrix [K, N]
    Returns:
        `(x_scaled, w_scaled, s)` where `s = mean(|X|, dim=0)^alpha` (clamped >= 1e-6).
    """
    act_scale = x.float().abs().mean(dim=0).clamp_min(1e-6)
    s = act_scale.pow(alpha)
    x_scaled = x.float() / s[None, :]
    w_scaled = w.float() * s[:, None]
    return x_scaled, w_scaled, s


def speculative_modified_rejection_sample(
    p: torch.Tensor,
    q: torch.Tensor,
    *,
    n_samples: int = 120_000,
    seed: int = 0,
) -> dict:
    """Monte-Carlo verification of Leviathan et al. Modified Rejection Sampling.

    Propose x ~ q, accept with prob min(1, p(x)/q(x)), otherwise resample from norm(max(0, p - q)).
    """
    gen = torch.Generator(device=p.device).manual_seed(seed)
    p = p.float() / p.float().sum()
    q = q.float() / q.float().sum()

    x = torch.multinomial(q, num_samples=n_samples, replacement=True, generator=gen)
    accept_prob = torch.clamp(p[x] / q[x].clamp_min(1e-12), max=1.0)
    u = torch.rand(n_samples, device=p.device, generator=gen)
    accepted = u < accept_prob

    residual = torch.clamp(p - q, min=0.0)
    n_rej = int((~accepted).sum().item())
    out = x.clone()
    if n_rej > 0 and residual.sum().item() > 0.0:
        p_prime = residual / residual.sum()
        out[~accepted] = torch.multinomial(p_prime, num_samples=n_rej, replacement=True, generator=gen)

    emp_p = torch.bincount(out, minlength=p.numel()).float() / n_samples
    tvd = 0.5 * (emp_p - p).abs().sum().item()
    emp_acc = accepted.float().mean().item()
    theory_acc = torch.minimum(p, q).sum().item()
    return {
        "empirical_p": emp_p,
        "tvd": tvd,
        "empirical_accept_rate": emp_acc,
        "theory_accept_rate": theory_acc,
    }


def speculative_expected_speedup(alpha: float, gamma: int, draft_cost_ratio: float) -> dict:
    """Exact expected tokens per verification step and small-batch speedup."""
    if abs(1.0 - alpha) < 1e-9:
        exp_tokens = float(gamma + 1)
    else:
        exp_tokens = (1.0 - alpha ** (gamma + 1)) / (1.0 - alpha)
    speedup = exp_tokens / (1.0 + gamma * draft_cost_ratio)
    return {
        "expected_tokens": exp_tokens,
        "speedup": speedup,
    }
