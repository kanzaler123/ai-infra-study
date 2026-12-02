"""Stage 0A · computer-bits-mem 参考实现（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

import struct

_DTYPE_BITS: dict[str, int] = {
    "fp32": 32,
    "fp16": 16,
    "bf16": 16,
    "fp8": 8,
    "int8": 8,
    "int4": 4,
}


def inspect_fp32_bits(value: float) -> dict[str, int | str | None]:
    """拆解单精度浮点数（IEEE-754 FP32）的 32 位比特结构。"""
    u32 = struct.unpack(">I", struct.pack(">f", float(value)))[0]
    sign = (u32 >> 31) & 1
    exp_raw = (u32 >> 23) & 0xFF
    mant_raw = u32 & 0x7FFFFF

    if exp_raw == 0:
        kind = "zero" if mant_raw == 0 else "subnormal"
        exp_unbiased: int | None = None
    elif exp_raw == 0xFF:
        kind = "inf" if mant_raw == 0 else "nan"
        exp_unbiased = None
    else:
        kind = "normal"
        exp_unbiased = exp_raw - 127

    return {
        "sign": sign,
        "exponent_bits": f"{exp_raw:08b}",
        "mantissa_bits": f"{mant_raw:023b}",
        "exponent_unbiased": exp_unbiased,
        "kind": kind,
    }


def simulate_bf16_round(value: float) -> float:
    """将输入浮点数按 IEEE-754 最近偶数舍入（RNE）转换为 BF16（1+8+7）并还原为 float。"""
    u32 = struct.unpack(">I", struct.pack(">f", float(value)))[0]
    abs_bits = u32 & 0x7FFFFFFF

    # NaN: 保留静默 NaN 标记位
    if abs_bits > 0x7F800000:
        qnan = (u32 & 0xFFFF0000) | 0x00400000
        return struct.unpack(">f", struct.pack(">I", qnan))[0]

    # +/-Inf 直接原样返回
    if abs_bits == 0x7F800000:
        return struct.unpack(">f", struct.pack(">I", u32))[0]

    # Round-to-Nearest-Even on lower 16 bits
    lsb = (u32 >> 16) & 1
    rounding_bias = 0x7FFF + lsb
    rounded_u32 = (u32 + rounding_bias) & 0xFFFF0000
    return struct.unpack(">f", struct.pack(">I", rounded_u32))[0]


def estimate_model_memory_bytes(
    num_params: int,
    dtype: str,
    kv_tokens: int = 0,
    num_layers: int = 0,
    num_kv_heads: int = 0,
    head_dim: int = 0,
) -> dict[str, int]:
    """估算模型静态权重与 KV Cache 的精确字节占用。"""
    key = dtype.strip().lower()
    if key not in _DTYPE_BITS:
        raise ValueError(f"Unsupported dtype: {dtype!r}. Expected one of {sorted(_DTYPE_BITS)}")
    for name, val in [
        ("num_params", num_params),
        ("kv_tokens", kv_tokens),
        ("num_layers", num_layers),
        ("num_kv_heads", num_kv_heads),
        ("head_dim", head_dim),
    ]:
        if isinstance(val, bool) or not isinstance(val, int) or val < 0:
            raise ValueError(f"{name} must be a non-negative integer, got {val!r}")

    bits = _DTYPE_BITS[key]
    weights_bytes = (num_params * bits + 7) // 8
    kv_elems = 2 * num_layers * num_kv_heads * head_dim * kv_tokens
    kv_cache_bytes = (kv_elems * bits + 7) // 8
    return {
        "weights_bytes": weights_bytes,
        "kv_cache_bytes": kv_cache_bytes,
        "total_bytes": weights_bytes + kv_cache_bytes,
    }


def estimate_transfer_time_ms(
    size_bytes: int,
    bandwidth_gbps: float,
    latency_ms: float = 0.0,
) -> float:
    """根据延迟 + 带宽模型估算数据传输总耗时（毫秒）。"""
    if size_bytes < 0:
        raise ValueError(f"size_bytes must be >= 0, got {size_bytes}")
    if bandwidth_gbps <= 0:
        raise ValueError(f"bandwidth_gbps must be > 0, got {bandwidth_gbps}")
    if latency_ms < 0:
        raise ValueError(f"latency_ms must be >= 0, got {latency_ms}")
    return latency_ms + (size_bytes / (bandwidth_gbps * 1e9)) * 1000.0
