"""Stage 3 Lab (Reference Solution): GGUF Block Quantization (Q8_0 / Q4_K), mmap Footprint & MoE Hybrid Offload."""

from __future__ import annotations

import torch


def quantize_q8_0(
    weights: torch.Tensor,
    *,
    block_size: int = 32,
) -> tuple[torch.Tensor, torch.Tensor]:
    if weights.shape[-1] % block_size != 0:
        raise ValueError(f"Last dim {weights.shape[-1]} must be divisible by block_size={block_size}")
    w = weights.float()
    lead_shape = w.shape[:-1]
    num_blocks = w.shape[-1] // block_size
    blocks = w.reshape(*lead_shape, num_blocks, block_size)
    max_abs = blocks.abs().amax(dim=-1)
    scales = max_abs / 127.0
    safe_scales = scales.unsqueeze(-1).clamp_min(1e-12)
    q_float = torch.where(
        scales.unsqueeze(-1) > 0,
        torch.round(blocks / safe_scales),
        torch.zeros_like(blocks),
    )
    qs = q_float.clamp(-127, 127).to(torch.int8)
    return qs, scales


def dequantize_q8_0(qs: torch.Tensor, scales: torch.Tensor) -> torch.Tensor:
    recon = qs.float() * scales.float().unsqueeze(-1)
    return recon.reshape(*qs.shape[:-2], qs.shape[-2] * qs.shape[-1])


def quantize_q4_k_superblock(weights: torch.Tensor) -> dict:
    if weights.shape[-1] % 256 != 0:
        raise ValueError(f"Last dim {weights.shape[-1]} must be divisible by 256 for Q4_K super-block")
    w = weights.float()
    orig_shape = tuple(w.shape)
    lead_shape = w.shape[:-1]
    num_sb = w.shape[-1] // 256
    sb = w.reshape(*lead_shape, num_sb, 8, 32)

    sub_min = torch.clamp(sb.amin(dim=-1), max=0.0)
    sub_max = sb.amax(dim=-1)
    raw_s = (sub_max - sub_min) / 15.0
    raw_m = -sub_min

    d = raw_s.amax(dim=-1, keepdim=True) / 63.0
    dmin = raw_m.amax(dim=-1, keepdim=True) / 63.0

    q_scales = torch.where(
        d > 0,
        torch.round(raw_s / d.clamp_min(1e-12)),
        torch.zeros_like(raw_s),
    ).clamp(0, 63).to(torch.uint8)
    q_mins = torch.where(
        dmin > 0,
        torch.round(raw_m / dmin.clamp_min(1e-12)),
        torch.zeros_like(raw_m),
    ).clamp(0, 63).to(torch.uint8)

    eff_s = (d * q_scales.float()).unsqueeze(-1)
    eff_m = (dmin * q_mins.float()).unsqueeze(-1)

    q4 = torch.where(
        eff_s > 0,
        torch.round((sb + eff_m) / eff_s.clamp_min(1e-12)),
        torch.zeros_like(sb),
    ).clamp(0, 15).to(torch.uint8)

    lo = q4[..., 0::2] & 0x0F
    hi = (q4[..., 1::2] & 0x0F) << 4
    packed_q4 = (lo | hi).to(torch.uint8)

    return {
        "d": d,
        "dmin": dmin,
        "q_scales": q_scales,
        "q_mins": q_mins,
        "packed_q4": packed_q4,
        "orig_shape": orig_shape,
        "bpw": (144.0 * 8.0) / 256.0,
    }


def dequantize_q4_k_superblock(packed: dict) -> torch.Tensor:
    d = packed["d"].float()
    dmin = packed["dmin"].float()
    q_scales = packed["q_scales"].float()
    q_mins = packed["q_mins"].float()
    packed_q4 = packed["packed_q4"]

    lo = (packed_q4 & 0x0F).float()
    hi = ((packed_q4 >> 4) & 0x0F).float()
    q4 = torch.stack([lo, hi], dim=-1).reshape(*packed_q4.shape[:-1], packed_q4.shape[-1] * 2)

    eff_s = (d * q_scales).unsqueeze(-1)
    eff_m = (dmin * q_mins).unsqueeze(-1)
    recon = eff_s * q4 - eff_m
    return recon.reshape(packed["orig_shape"])


def estimate_gguf_mmap_footprint(
    *,
    num_params_b: float,
    bpw: float,
    n_layers: int,
    n_kv_heads: int,
    head_dim: int,
    ctx_len: int,
    kv_bytes: float = 2.0,
    ram_gb: float = 32.0,
    vram_gb: float = 16.0,
    gpu_layers: int = 0,
) -> dict:
    gib = float(1024**3)
    model_gib = (num_params_b * 1e9 * (bpw / 8.0)) / gib
    kv_gib = (2.0 * n_layers * n_kv_heads * head_dim * ctx_len * kv_bytes) / gib
    gpu_frac = min(max(gpu_layers, 0), n_layers) / float(n_layers)
    total_gib = model_gib + kv_gib
    gpu_vram_gib = gpu_frac * total_gib
    cpu_ram_gib = (1.0 - gpu_frac) * total_gib
    return {
        "model_gib": model_gib,
        "kv_gib": kv_gib,
        "gpu_vram_gib": gpu_vram_gib,
        "cpu_ram_gib": cpu_ram_gib,
        "vram_oom": gpu_vram_gib > vram_gb,
        "thrashing_risk": cpu_ram_gib > ram_gb * 0.85,
    }


def plan_moe_hybrid_offload(
    layers: list[dict],
    *,
    vram_budget_gb: float,
    gpu_bw_gbs: float,
    cpu_bw_gbs: float,
    pcie_bw_gbs: float,
    active_expert_ratio: float,
    activation_mb_per_layer: float = 0.032,
) -> dict:
    remaining_vram = float(vram_budget_gb)
    dense_devices: list[str] = []
    routed_devices: list[str] = []

    gpu_dense_gb = 0.0
    cpu_dense_gb = 0.0
    gpu_routed_gb = 0.0
    cpu_routed_gb = 0.0
    gpu_dense_layers = 0
    gpu_routed_layers = 0
    cpu_routed_layers = 0

    # Pass 1: prioritize hot dense weights (Attention + Router + Shared Expert) on GPU
    for layer in layers:
        d_gb = float(layer["dense_gb"])
        if d_gb <= remaining_vram + 1e-12:
            dense_devices.append("gpu")
            remaining_vram -= d_gb
            gpu_dense_gb += d_gb
            gpu_dense_layers += 1
        else:
            dense_devices.append("cpu")
            cpu_dense_gb += d_gb

    # Pass 2: greedily place routed experts onto remaining VRAM
    for layer in layers:
        r_gb = float(layer.get("routed_experts_gb", 0.0))
        if not layer.get("is_moe", False) or r_gb <= 0.0:
            routed_devices.append("none")
            continue
        if r_gb <= remaining_vram + 1e-12:
            routed_devices.append("gpu")
            remaining_vram -= r_gb
            gpu_routed_gb += r_gb
            gpu_routed_layers += 1
        else:
            routed_devices.append("cpu")
            cpu_routed_gb += r_gb
            cpu_routed_layers += 1

    gpu_active_gb = gpu_dense_gb + active_expert_ratio * gpu_routed_gb
    cpu_active_gb = cpu_dense_gb + active_expert_ratio * cpu_routed_gb
    pcie_act_gb = (cpu_routed_layers * 2.0 * activation_mb_per_layer) / 1024.0

    hybrid_compute_ms = (
        gpu_active_gb / gpu_bw_gbs + cpu_active_gb / cpu_bw_gbs + pcie_act_gb / pcie_bw_gbs
    ) * 1000.0
    naive_pcie_stream_ms = (
        gpu_active_gb / gpu_bw_gbs + cpu_active_gb / pcie_bw_gbs
    ) * 1000.0
    speedup_vs_naive = naive_pcie_stream_ms / max(hybrid_compute_ms, 1e-12)

    placements = [
        {
            "name": layer["name"],
            "dense_device": dense_devices[i],
            "routed_device": routed_devices[i],
        }
        for i, layer in enumerate(layers)
    ]

    return {
        "vram_used_gb": gpu_dense_gb + gpu_routed_gb,
        "cpu_ram_used_gb": cpu_dense_gb + cpu_routed_gb,
        "gpu_dense_layers": gpu_dense_layers,
        "gpu_routed_layers": gpu_routed_layers,
        "cpu_routed_layers": cpu_routed_layers,
        "hybrid_compute_ms": hybrid_compute_ms,
        "naive_pcie_stream_ms": naive_pcie_stream_ms,
        "speedup_vs_naive": speedup_vs_naive,
        "placements": placements,
    }
