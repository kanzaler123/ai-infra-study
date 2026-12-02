"""Stage 0C Reference Solution: PyTorch Stride Zero-Copy Views, Precision Units & FLOPs."""

from __future__ import annotations

import torch

DTYPE_BYTES = {
    "fp32": 4.0,
    "tf32": 4.0,
    "fp16": 2.0,
    "bf16": 2.0,
    "fp8": 1.0,
    "int8": 1.0,
    "int4": 0.5,
}


def inspect_zero_copy_transpose(rows: int = 8, cols: int = 16) -> dict:
    """Demonstrate that transpose shares underlying storage via Stride swap."""
    base = torch.arange(rows * cols, dtype=torch.float32).reshape(rows, cols)
    transposed = base.transpose(0, 1)
    contiguous_copy = transposed.contiguous()
    return {
        "base_stride": tuple(base.stride()),
        "transposed_stride": tuple(transposed.stride()),
        "transposed_is_contiguous": transposed.is_contiguous(),
        "transpose_shares_storage": base.data_ptr() == transposed.data_ptr(),
        "contiguous_allocates_new_buffer": base.data_ptr() != contiguous_copy.data_ptr(),
    }


def tensor_bytes_gib(num_elements: int, dtype_name: str) -> float:
    """Convert element count + precision into exact GiB (1024^3 bytes)."""
    key = dtype_name.lower()
    if key not in DTYPE_BYTES:
        raise ValueError(f"Unsupported dtype: {dtype_name}")
    return (num_elements * DTYPE_BYTES[key]) / (1024**3)


def transformer_layer_forward_flops(batch: int, seq_len: int, hidden_dim: int) -> dict[str, int]:
    """First-order FLOPs breakdown for one standard Transformer block forward pass.

    Linear projections (QKV + O = 4d^2, FFN = 8d^2) => ~24 * B * S * d^2 FLOPs.
    Self-attention (QK^T + PV) => 4 * B * S^2 * d FLOPs.
    """
    linear_flops = 24 * batch * seq_len * (hidden_dim**2)
    attn_flops = 4 * batch * (seq_len**2) * hidden_dim
    return {
        "linear_flops": linear_flops,
        "attn_flops": attn_flops,
        "total_flops": linear_flops + attn_flops,
    }


def compute_element_byte_address(
    base_ptr: int,
    indices: tuple[int, ...],
    strides: tuple[int, ...],
    storage_offset: int,
    element_size: int,
) -> int:
    """Exact byte address formula of PyTorch `TensorImpl` + `UntypedStorage`:

        addr = base_ptr + (storage_offset + sum(i_k * stride_k)) * element_size
    """
    if len(indices) != len(strides):
        raise ValueError("indices and strides must have identical rank")
    linear_elem_offset = storage_offset + sum(i * s for i, s in zip(indices, strides))
    return base_ptr + linear_elem_offset * element_size


def safe_flatten_view_or_copy(x: torch.Tensor) -> tuple[torch.Tensor, bool]:
    """Flatten `x` to 1D while explicitly reporting whether a memory copy occurred.

    Uses `view(-1)` first (zero-copy invariant); falls back to `.contiguous().view(-1)`
    only when strides are incompatible, returning `(flat_tensor, did_copy)`.
    """
    try:
        return x.view(-1), False
    except RuntimeError:
        return x.contiguous().view(-1), True
