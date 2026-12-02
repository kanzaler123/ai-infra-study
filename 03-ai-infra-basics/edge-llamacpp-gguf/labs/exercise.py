"""Stage 3 Lab (Kata Exercise): GGUF Block Quantization (Q8_0 / Q4_K), mmap Footprint & MoE Hybrid Offload.

运行验证：
  python scripts/run-labs.py --node edge-llamacpp-gguf --mode exercise
核对参考答案：
  python scripts/run-labs.py --node edge-llamacpp-gguf --mode solution
"""

from __future__ import annotations

import torch


def quantize_q8_0(
    weights: torch.Tensor,
    *,
    block_size: int = 32,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Symmetric GGML Q8_0 block quantization along the last dimension.

    - `weights` last dimension must be divisible by `block_size` (default 32).
    - Reshape to `[..., num_blocks, block_size]`.
    - `scales = max(|block|) / 127.0` (float32, shape `[..., num_blocks]`).
    - When a block is all zeros (`scale == 0`), quantized values must be all zeros (no NaN!).
    - `qs = clamp(round(block / scales), -127, 127).to(torch.int8)`.
    Return `(qs, scales)`.
    """
    # TODO(Kata): 实现 GGML Q8_0 对称块量化（处理全零块防除零），返回 (qs, scales)
    raise NotImplementedError("TODO(Kata): implement quantize_q8_0")


def dequantize_q8_0(qs: torch.Tensor, scales: torch.Tensor) -> torch.Tensor:
    """Dequantize Q8_0 blocks back to float32 tensor with last dim `num_blocks * block_size`."""
    # TODO(Kata): 按 scales * qs 还原 Q8_0 浮点张量并恢复二维/一维形状
    raise NotImplementedError("TODO(Kata): implement dequantize_q8_0")


def quantize_q4_k_superblock(weights: torch.Tensor) -> dict:
    """Two-level GGML Q4_K super-block quantization (256 weights = 8 sub-blocks x 32).

    - `weights` last dimension must be divisible by 256.
    - View as `[..., num_sb, 8, 32]`.
    - Per sub-block (32 weights):
        sub_min = clamp(min(block), max=0.0)
        sub_max = max(block)
        raw_s   = (sub_max - sub_min) / 15.0
        raw_m   = -sub_min  (non-negative offset)
    - Super-block level (across the 8 sub-blocks):
        d        = max(raw_s) / 63.0  (shape `[..., num_sb, 1]`)
        dmin     = max(raw_m) / 63.0  (shape `[..., num_sb, 1]`)
        q_scales = clamp(round(raw_s / d), 0, 63).to(torch.uint8)      (0 where d == 0)
        q_mins   = clamp(round(raw_m / dmin), 0, 63).to(torch.uint8)   (0 where dmin == 0)
    - Effective sub-block params: `eff_s = d * q_scales`, `eff_m = dmin * q_mins`.
    - 4-bit unsigned weights: `q4 = clamp(round((block + eff_m) / eff_s), 0, 15).to(torch.uint8)` (0 where eff_s == 0).
    - Nibble bit-packing along the 32-element axis into 16 uint8 bytes:
        `packed_q4 = (q4[..., 0::2] & 0x0F) | ((q4[..., 1::2] & 0x0F) << 4)`.
    - Return dict containing:
        "d", "dmin", "q_scales", "q_mins", "packed_q4", "orig_shape", "bpw"
      where `"bpw"` is the GGUF block_q4_K bits-per-weight (`144 * 8 / 256 = 4.5`).
    """
    # TODO(Kata): 实现 Q4_K 二级超块（8x32, 6-bit 子尺度/偏移 + 4-bit Nibble 打包）量化
    raise NotImplementedError("TODO(Kata): implement quantize_q4_k_superblock")


def dequantize_q4_k_superblock(packed: dict) -> torch.Tensor:
    """Unpack 4-bit nibbles and reconstruct float32 tensor from `quantize_q4_k_superblock` output."""
    # TODO(Kata): 解包 packed_q4 高低 4-bit Nibble，按 (d*q_scales)*q4 - (dmin*q_mins) 还原张量
    raise NotImplementedError("TODO(Kata): implement dequantize_q4_k_superblock")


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
    """Estimate GGUF mmap model + KV memory split across GPU VRAM and CPU RAM (in GiB, 1024^3).

    - `model_gib = (num_params_b * 1e9 * (bpw / 8.0)) / (1024 ** 3)`
    - `kv_gib = (2 * n_layers * n_kv_heads * head_dim * ctx_len * kv_bytes) / (1024 ** 3)`
    - `gpu_frac = min(max(gpu_layers, 0), n_layers) / n_layers`
    - `gpu_vram_gib = gpu_frac * (model_gib + kv_gib)`
    - `cpu_ram_gib = (1.0 - gpu_frac) * (model_gib + kv_gib)`
    - `vram_oom = gpu_vram_gib > vram_gb`
    - `thrashing_risk = cpu_ram_gib > ram_gb * 0.85` (leaves 15% OS headroom before page-cache thrashing)
    Return dict with keys:
      "model_gib", "kv_gib", "gpu_vram_gib", "cpu_ram_gib", "vram_oom", "thrashing_risk".
    """
    # TODO(Kata): 核算 GGUF 模型与 KV Cache 的 GiB 显存/内存账本，并判定 OOM 与 mmap 抖动风险
    raise NotImplementedError("TODO(Kata): implement estimate_gguf_mmap_footprint")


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
    """Plan hot/cold CPU-GPU placement for an MoE model and compare decode latency vs naive PCIe streaming.

    Each item in `layers` has:
      {"name": str, "dense_gb": float, "routed_experts_gb": float, "is_moe": bool}

    Placement policy (2-pass hot-first):
      1. Pass 1 (Hot Dense First): Place each layer's `dense_gb` (Attention + Router + Shared Expert)
         onto GPU if it fits in remaining `vram_budget_gb`, else CPU.
      2. Pass 2 (Routed Experts): With remaining `vram_budget_gb`, greedily place whole layers'
         `routed_experts_gb` onto GPU; any that don't fit stay resident in CPU RAM.

    Decode per-token latency model (milliseconds):
      - `gpu_active_gb = gpu_dense_gb + active_expert_ratio * gpu_routed_gb`
      - `cpu_active_gb = cpu_dense_gb + active_expert_ratio * cpu_routed_gb`
      - `pcie_act_gb = (cpu_handoff_layers * 2.0 * activation_mb_per_layer) / 1024.0`
        (where `cpu_handoff_layers` counts layers with `routed_experts_gb > 0` placed on CPU while dense is on GPU,
         or layers transitioning between GPU and CPU; specifically count layers where routed experts are on CPU
         and `routed_experts_gb > 0`).
      - `hybrid_compute_ms = (gpu_active_gb / gpu_bw_gbs + cpu_active_gb / cpu_bw_gbs + pcie_act_gb / pcie_bw_gbs) * 1000.0`
      - `naive_pcie_stream_ms = (gpu_active_gb / gpu_bw_gbs + cpu_active_gb / pcie_bw_gbs) * 1000.0`
      - `speedup_vs_naive = naive_pcie_stream_ms / max(hybrid_compute_ms, 1e-12)`

    Return dict with:
      "vram_used_gb", "cpu_ram_used_gb", "gpu_dense_layers", "gpu_routed_layers",
      "cpu_routed_layers", "hybrid_compute_ms", "naive_pcie_stream_ms",
      "speedup_vs_naive", "placements" (list of {"name", "dense_device", "routed_device"}).
    """
    # TODO(Kata): 实现热稠密部优先驻留 GPU、冷路由专家由 CPU 就地计算的 MoE 异构卸载规划器
    raise NotImplementedError("TODO(Kata): implement plan_moe_hybrid_offload")
