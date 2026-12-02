"""Stage 4 Lab (Reference Solution): CuTe Layout/Swizzle, MXFP4/NVFP4 Microscaling & Fused Linear Cross-Entropy."""

from __future__ import annotations

import torch

E2M1_POS_LEVELS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)
_E2M1_TABLE = torch.tensor(E2M1_POS_LEVELS, dtype=torch.float32)


def cute_layout_offset(
    coord: tuple[int, ...],
    shape: tuple[int, ...],
    stride: tuple[int, ...],
) -> int:
    if not (len(coord) == len(shape) == len(stride)):
        raise ValueError("coord, shape, and stride must have identical rank")
    offset = 0
    for c, s, d in zip(coord, shape, stride):
        if c < 0 or c >= s:
            raise ValueError(f"Coordinate {c} out of bounds for shape dimension {s}")
        offset += int(c) * int(d)
    return offset


def cute_swizzle(offset: int, b_bits: int, m_base: int, s_shift: int) -> int:
    if b_bits < 0 or m_base < 0 or s_shift < b_bits:
        raise ValueError(f"Invalid Swizzle<{b_bits}, {m_base}, {s_shift}>: require S >= B >= 0, M >= 0")
    mask = ((1 << b_bits) - 1) << m_base
    return offset ^ ((offset >> s_shift) & mask)


def count_bank_conflicts(
    byte_offsets: list[int],
    *,
    num_banks: int = 32,
    bank_width_bytes: int = 4,
) -> int:
    if not byte_offsets:
        return 0
    bank_words: dict[int, set[int]] = {}
    for off in byte_offsets:
        word = off // bank_width_bytes
        bank = word % num_banks
        bank_words.setdefault(bank, set()).add(word)
    return max(len(words) for words in bank_words.values())


def _encode_e2m1(y: torch.Tensor) -> torch.Tensor:
    table = _E2M1_TABLE.to(device=y.device, dtype=y.dtype)
    sign_bit = (y < 0).to(torch.uint8)
    mag_idx = (y.abs().unsqueeze(-1) - table).abs().argmin(dim=-1).to(torch.uint8)
    # Canonicalize -0.0 to +0.0 code (0)
    sign_bit = torch.where(mag_idx == 0, torch.zeros_like(sign_bit), sign_bit)
    return (sign_bit << 3) | mag_idx


def _decode_e2m1(codes: torch.Tensor) -> torch.Tensor:
    table = _E2M1_TABLE.to(device=codes.device)
    mag_idx = (codes & 0x07).long()
    sign = torch.where(((codes >> 3) & 0x01) == 1, -1.0, 1.0)
    return sign * table[mag_idx]


def quantize_mxfp4(x: torch.Tensor, *, block_size: int = 32) -> dict:
    if x.shape[-1] % block_size != 0:
        raise ValueError(f"Last dim {x.shape[-1]} must be divisible by block_size={block_size}")
    xf = x.float()
    orig_shape = tuple(xf.shape)
    blocks = xf.reshape(*xf.shape[:-1], xf.shape[-1] // block_size, block_size)
    amax = blocks.abs().amax(dim=-1)
    scales = torch.where(
        amax > 0,
        torch.pow(2.0, torch.ceil(torch.log2(amax.clamp_min(1e-12) / 6.0))),
        torch.zeros_like(amax),
    )
    safe_s = scales.unsqueeze(-1).clamp_min(1e-12)
    normed = torch.where(scales.unsqueeze(-1) > 0, blocks / safe_s, torch.zeros_like(blocks))
    codes = _encode_e2m1(normed)
    return {
        "codes": codes,
        "scales": scales,
        "orig_shape": orig_shape,
        "block_size": block_size,
        "bpw": 4.0 + 8.0 / float(block_size),
    }


def dequantize_mxfp4(q_pack: dict) -> torch.Tensor:
    vals = _decode_e2m1(q_pack["codes"]) * q_pack["scales"].float().unsqueeze(-1)
    return vals.reshape(q_pack["orig_shape"])


def _quantize_positive_e4m3(val: torch.Tensor) -> torch.Tensor:
    clamped = val.clamp(min=2.0**-9, max=448.0)
    mantissa, exp = torch.frexp(clamped)
    # 3 explicit mantissa bits => 16 steps in [0.5, 1.0) -> step = 1/16
    q_mantissa = torch.round(mantissa * 16.0) / 16.0
    q_val = torch.ldexp(q_mantissa, exp).clamp(max=448.0)
    return torch.where(val > 0, q_val, torch.zeros_like(val))


def quantize_nvfp4(x: torch.Tensor, *, block_size: int = 16) -> dict:
    if x.shape[-1] % block_size != 0:
        raise ValueError(f"Last dim {x.shape[-1]} must be divisible by block_size={block_size}")
    xf = x.float()
    orig_shape = tuple(xf.shape)
    global_amax = float(xf.abs().max().item())
    global_scale = (global_amax / (6.0 * 448.0)) if global_amax > 0.0 else 1.0

    blocks = xf.reshape(*xf.shape[:-1], xf.shape[-1] // block_size, block_size)
    amax = blocks.abs().amax(dim=-1)
    raw_local = (amax / 6.0) / max(global_scale, 1e-12)
    local_scales = _quantize_positive_e4m3(raw_local)
    eff_scales = (global_scale * local_scales).unsqueeze(-1)
    normed = torch.where(eff_scales > 0, blocks / eff_scales.clamp_min(1e-12), torch.zeros_like(blocks))
    codes = _encode_e2m1(normed)
    return {
        "codes": codes,
        "local_scales": local_scales,
        "global_scale": global_scale,
        "orig_shape": orig_shape,
        "block_size": block_size,
        "bpw": 4.0 + 8.0 / float(block_size),
    }


def dequantize_nvfp4(q_pack: dict) -> torch.Tensor:
    eff_scales = (float(q_pack["global_scale"]) * q_pack["local_scales"].float()).unsqueeze(-1)
    vals = _decode_e2m1(q_pack["codes"]) * eff_scales
    return vals.reshape(q_pack["orig_shape"])


def fused_linear_cross_entropy_chunked(
    hidden: torch.Tensor,
    weight: torch.Tensor,
    targets: torch.Tensor,
    *,
    chunk_size: int = 32,
    ignore_index: int = -100,
) -> dict:
    h = hidden.detach().float()
    w = weight.detach().float()
    t = targets.detach().long()
    n_tokens, d_model = h.shape
    vocab_size = w.shape[0]

    valid_all = t != ignore_index
    n_valid = int(valid_all.sum().item())
    if n_valid == 0:
        raise ValueError("targets must contain at least one non-ignored label")

    grad_hidden = torch.zeros_like(h)
    grad_weight = torch.zeros_like(w)
    total_nll = 0.0

    for s in range(0, n_tokens, chunk_size):
        e = min(s + chunk_size, n_tokens)
        h_c = h[s:e]
        t_c = t[s:e]
        valid_c = t_c != ignore_index

        logits_c = h_c @ w.T  # Only [chunk, V] materialized!
        lse_c = torch.logsumexp(logits_c, dim=-1, keepdim=True)
        log_probs_c = logits_c - lse_c
        probs_c = log_probs_c.exp()

        if valid_c.any():
            v_idx = torch.nonzero(valid_c, as_tuple=True)[0]
            v_tgt = t_c[v_idx]
            total_nll += float((-log_probs_c[v_idx, v_tgt]).sum().item())

            d_logits_c = probs_c
            d_logits_c[v_idx, v_tgt] -= 1.0
            d_logits_c[~valid_c] = 0.0
            d_logits_c /= float(n_valid)

            grad_hidden[s:e] = d_logits_c @ w
            grad_weight += d_logits_c.T @ h_c

    peak_elems = min(chunk_size, n_tokens) * vocab_size
    naive_elems = n_tokens * vocab_size
    return {
        "loss": total_nll / float(n_valid),
        "grad_hidden": grad_hidden,
        "grad_weight": grad_weight,
        "peak_logits_elements": peak_elems,
        "naive_logits_elements": naive_elems,
        "memory_reduction_ratio": naive_elems / float(peak_elems),
    }
