"""Stage 0A · computer-bits-mem 红灯驱动 Kata 练习模板。

运行测试（初始应全部红灯 [TODO]）：
    python scripts/run-labs.py --node computer-bits-mem
"""

from __future__ import annotations


def inspect_fp32_bits(value: float) -> dict[str, int | str | None]:
    """拆解单精度浮点数（IEEE-754 FP32）的 32 位比特结构。

    返回字典必须包含以下 5 个键：
    - `"sign"`: int，0 表示正，1 表示负
    - `"exponent_bits"`: str，长度 8 的二进制字符串（如 `"01111111"`）
    - `"mantissa_bits"`: str，长度 23 的二进制字符串
    - `"exponent_unbiased"`: int | None；仅当为 normal 规范数时为 `exp_raw - 127`，否则为 None
    - `"kind"`: str，取值为 `"zero"` / `"subnormal"` / `"normal"` / `"inf"` / `"nan"` 之一
    """
    # TODO(Kata): 使用 struct.pack(">f", ...) 提取 FP32 符号、指数、尾数并分类
    raise NotImplementedError("TODO(Kata): implement inspect_fp32_bits")


def simulate_bf16_round(value: float) -> float:
    """将输入浮点数按 IEEE-754 最近偶数舍入（RNE）转换为 BF16（1+8+7）并还原为 float。

    要求：
    1. 正确处理 0.0、-0.0、+inf、-inf、NaN。
    2. 对普通 FP32 数值的低 16 位执行 Round-to-Nearest-Even（刚好卡在一半 `0x8000` 时向偶数位舍入）。
    3. 保留与 FP32 一致的 8 位指数动态范围（如 `1e30` 不会溢出）。
    """
    # TODO(Kata): 实现 BF16 Round-to-Nearest-Even 位级舍入
    raise NotImplementedError("TODO(Kata): implement simulate_bf16_round")


def estimate_model_memory_bytes(
    num_params: int,
    dtype: str,
    kv_tokens: int = 0,
    num_layers: int = 0,
    num_kv_heads: int = 0,
    head_dim: int = 0,
) -> dict[str, int]:
    """估算模型静态权重与 KV Cache 的精确字节占用。

    参数：
        num_params: 模型参数总数（必须 >= 0）。
        dtype: 数据类型字符串（不区分大小写），支持 `"fp32"`, `"fp16"`, `"bf16"`, `"fp8"`, `"int8"`, `"int4"`。
        kv_tokens, num_layers, num_kv_heads, head_dim: KV Cache 维度参数（均须 >= 0）。

    返回：
        `{"weights_bytes": int, "kv_cache_bytes": int, "total_bytes": int}`。
        若 dtype 未知或任意计数为负数，抛出 ValueError。
    """
    # TODO(Kata): 校验参数并按位宽精确计算权重、KV Cache 及总字节数
    raise NotImplementedError("TODO(Kata): implement estimate_model_memory_bytes")


def estimate_transfer_time_ms(
    size_bytes: int,
    bandwidth_gbps: float,
    latency_ms: float = 0.0,
) -> float:
    """根据传输模型 `T = latency_ms + (size_bytes / (bandwidth_gbps * 1e9)) * 1000` 计算总耗时（毫秒）。

    说明：
        `bandwidth_gbps` 的单位为 GB/s（十进制 `1e9` 字节/秒）。
        若 `size_bytes < 0`、`bandwidth_gbps <= 0` 或 `latency_ms < 0`，抛出 ValueError。
    """
    # TODO(Kata): 实现传输延迟 + 带宽耗时计算
    raise NotImplementedError("TODO(Kata): implement estimate_transfer_time_ms")
