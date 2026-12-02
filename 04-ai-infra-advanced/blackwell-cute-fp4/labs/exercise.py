"""Stage 4 Lab (Kata Exercise): CuTe Layout/Swizzle, MXFP4/NVFP4 Microscaling & Fused Linear Cross-Entropy.

运行验证：
  python scripts/run-labs.py --node blackwell-cute-fp4 --mode exercise
核对参考答案：
  python scripts/run-labs.py --node blackwell-cute-fp4 --mode solution
"""

from __future__ import annotations

import torch

# Exact FP4 E2M1 positive magnitude levels (sign bit stored in bit 3: 0x08)
E2M1_POS_LEVELS = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)


def cute_layout_offset(
    coord: tuple[int, ...],
    shape: tuple[int, ...],
    stride: tuple[int, ...],
) -> int:
    """Evaluate CuTe Layout(shape, stride) at multi-dimensional logical coordinate `coord`.

    Validate `len(coord) == len(shape) == len(stride)` and `0 <= c < s` for every dimension
    (raise `ValueError` otherwise). Return `sum(c * d for c, d in zip(coord, stride))`.
    """
    # TODO(Kata): 实现 CuTe Layout (Shape, Stride) 坐标边界检查与物理偏移内积计算
    raise NotImplementedError("TODO(Kata): implement cute_layout_offset")


def cute_swizzle(offset: int, b_bits: int, m_base: int, s_shift: int) -> int:
    """Apply CuTe involutive bit-XOR swizzle `Swizzle<B, M, S>(offset)`.

    Formula: `offset ^ ((offset >> s_shift) & (((1 << b_bits) - 1) << m_base))`.
    Raise `ValueError` if `s_shift < b_bits` (overlapping source/target bits breaks bijectivity).
    """
    # TODO(Kata): 实现 CuTe Swizzle<B, M, S> 自逆位异或重映射并校验 S >= B
    raise NotImplementedError("TODO(Kata): implement cute_swizzle")


def count_bank_conflicts(
    byte_offsets: list[int],
    *,
    num_banks: int = 32,
    bank_width_bytes: int = 4,
) -> int:
    """Count maximum Shared Memory bank conflict degree for a warp's simultaneous byte accesses.

    - Each access maps to word address `w = off // bank_width_bytes` and `bank = w % num_banks`.
    - Multiple accesses to the *same* word address in a bank are served via hardware broadcast (1 txn).
    - Distinct word addresses mapping to the same bank serialize into k-way bank conflicts.
    - Return max distinct word addresses hitting any single bank (1 = conflict-free; 0 if empty).
    """
    # TODO(Kata): 模拟 CUDA 32-Bank Shared Memory 冲突度统计（正确处理同字广播）
    raise NotImplementedError("TODO(Kata): implement count_bank_conflicts")


def quantize_mxfp4(x: torch.Tensor, *, block_size: int = 32) -> dict:
    """OCP MXFP4 microscaling quantization: 32 elements share 1 power-of-2 E8M0 scale + E2M1 4-bit codes.

    - Last dim of `x` must be divisible by `block_size` (default 32).
    - Per block: `amax = max(|block|)`; if `amax == 0`, `scale = 0.0`,
      else `scale = 2.0 ** ceil(log2(amax / 6.0))` (exact power-of-2 E8M0 scale).
    - Normalize `y = block / scale` (0 where scale == 0), snap to nearest E2M1 level in
      `E2M1_POS_LEVELS` with sign bit in bit 3 (`code = (sign_bit << 3) | mag_idx`, uint8 in [0, 15]).
    - Return dict: `{"codes": uint8, "scales": float32, "orig_shape": tuple, "block_size": int, "bpw": float}`
      where `bpw = 4.0 + 8.0 / block_size` (4.25 for block_size=32).
    """
    # TODO(Kata): 实现 OCP MXFP4（每 32 元素共享 E8M0 2-幂尺度 + E2M1 码字编码）
    raise NotImplementedError("TODO(Kata): implement quantize_mxfp4")


def dequantize_mxfp4(q_pack: dict) -> torch.Tensor:
    """Dequantize OCP MXFP4 payload back to float32 tensor of `orig_shape`."""
    # TODO(Kata): 解码 E2M1 码字并乘回 E8M0 块尺度还原 MXFP4 张量
    raise NotImplementedError("TODO(Kata): implement dequantize_mxfp4")


def quantize_nvfp4(x: torch.Tensor, *, block_size: int = 16) -> dict:
    """Blackwell NVFP4 two-level microscaling: global FP32 scale + per-16 FP8 E4M3 local scale + E2M1.

    - Last dim of `x` must be divisible by `block_size` (default 16).
    - `global_scale = max(|x|) / (6.0 * 448.0)` (if tensor is all zeros, `global_scale = 1.0`).
    - Per block: `raw_local = (block_amax / 6.0) / global_scale`; quantize positive `raw_local`
      to FP8 E4M3 precision (clamp to [2^-9, 448.0], round 3-bit mantissa via `frexp`: `round(m * 16) / 16`;
      0.0 for all-zero blocks).
    - Effective block scale `eff_scale = global_scale * local_scales`.
    - Snap `block / eff_scale` to nearest E2M1 4-bit code (`uint8` in [0, 15]).
    - Return dict:
      `{"codes": uint8, "local_scales": float32, "global_scale": float, "orig_shape": tuple, "block_size": int, "bpw": float}`
      where `bpw = 4.0 + 8.0 / block_size` (4.5 for block_size=16).
    """
    # TODO(Kata): 实现 Blackwell NVFP4 两级微缩放（全局 FP32 + 每 16 元素 E4M3 精细尺度 + E2M1）
    raise NotImplementedError("TODO(Kata): implement quantize_nvfp4")


def dequantize_nvfp4(q_pack: dict) -> torch.Tensor:
    """Dequantize Blackwell NVFP4 payload back to float32 tensor of `orig_shape`."""
    # TODO(Kata): 解码 NVFP4 E2M1 码字并乘回 global_scale * local_scales 还原张量
    raise NotImplementedError("TODO(Kata): implement dequantize_nvfp4")


def fused_linear_cross_entropy_chunked(
    hidden: torch.Tensor,
    weight: torch.Tensor,
    targets: torch.Tensor,
    *,
    chunk_size: int = 32,
    ignore_index: int = -100,
) -> dict:
    """Liger-Kernel style chunked Fused Linear Cross-Entropy without materializing full `[N, V]` logits.

    - `hidden`: `[N, D]`, `weight`: `[V, D]`, `targets`: `[N]` (long).
    - Iterate over token chunks `[s:e]` of size `chunk_size`:
        1. Compute local `logits_c = hidden[s:e] @ weight.T` (only `[c, V]` live in memory!).
        2. Compute numerically stable chunk NLL loss (ignoring `ignore_index`) and exact
           `d_logits_c = (softmax(logits_c) - one_hot(targets_c)) / n_valid` (0 on ignored rows).
        3. Immediately compute `grad_hidden[s:e] = d_logits_c @ weight` and accumulate
           `grad_weight += d_logits_c.T @ hidden[s:e]`.
    - Return dict with:
        "loss" (float), "grad_hidden" (`[N, D]` tensor), "grad_weight" (`[V, D]` tensor),
        "peak_logits_elements" (`min(chunk_size, N) * V`),
        "naive_logits_elements" (`N * V`),
        "memory_reduction_ratio" (`naive_logits_elements / peak_logits_elements`).
    """
    # TODO(Kata): 实现分块流式 Fused Linear Cross-Entropy（零全量 logits 落盘，精确返回 loss 与 dH/dW）
    raise NotImplementedError("TODO(Kata): implement fused_linear_cross_entropy_chunked")
