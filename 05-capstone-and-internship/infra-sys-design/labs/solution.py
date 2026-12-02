"""Stage 5 Lab (Solution): Back-of-the-Envelope AI Infra Quantitative Calculator Library."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    """Transformer model dimensions needed for quantitative Infra sizing."""

    name: str
    params_b: float
    layers: int
    n_kv_heads: int
    head_dim: int


@dataclass(frozen=True)
class GpuSpec:
    """Accelerator hardware specifications."""

    name: str
    hbm_gb: float
    hbm_bw_tbps: float
    peak_tflops: float
    usd_per_hour: float = 2.5


def kv_bytes_per_token(model: ModelSpec, kv_dtype_bytes: int = 2) -> int:
    if kv_dtype_bytes <= 0:
        raise ValueError("kv_dtype_bytes must be positive")
    return 2 * model.layers * model.n_kv_heads * model.head_dim * kv_dtype_bytes


def max_kv_concurrency(
    model: ModelSpec,
    gpu: GpuSpec,
    seq_len: int,
    tp: int = 1,
    weight_bytes: float = 2.0,
    kv_dtype_bytes: int = 2,
    hbm_usable_ratio: float = 0.85,
) -> int:
    if seq_len <= 0 or tp < 1:
        raise ValueError("seq_len must be positive and tp >= 1")
    weight_gb_per_gpu = (model.params_b * weight_bytes) / tp
    usable_kv_gb_per_gpu = max(0.0, gpu.hbm_gb * hbm_usable_ratio - weight_gb_per_gpu)
    kv_gb_per_seq = (kv_bytes_per_token(model, kv_dtype_bytes) * seq_len) / (1024**3)
    return int((usable_kv_gb_per_gpu * tp) // kv_gb_per_seq)


def roofline_critical_batch(gpu: GpuSpec, weight_bytes: float = 2.0) -> tuple[float, float]:
    if gpu.hbm_bw_tbps <= 0 or weight_bytes <= 0:
        raise ValueError("hbm_bw_tbps and weight_bytes must be positive")
    ridge_ai = gpu.peak_tflops / gpu.hbm_bw_tbps
    critical_batch = (weight_bytes * ridge_ai) / 2.0
    return ridge_ai, critical_batch


def littles_law_concurrency(arrival_qps: float, mean_latency_s: float) -> float:
    if arrival_qps < 0 or mean_latency_s < 0:
        raise ValueError("arrival_qps and mean_latency_s must be non-negative")
    return arrival_qps * mean_latency_s


def zero_and_tp_comm_analysis(
    params_b: float,
    dp: int,
    tp: int,
    hidden_dim: int,
    seq_len: int,
    batch_size: int,
    dtype_bytes: int = 2,
    zero_stage: int = 3,
) -> dict[str, float]:
    if dp < 1 or tp < 1:
        raise ValueError("dp and tp must be >= 1")
    if zero_stage not in (1, 2, 3):
        raise ValueError("zero_stage must be 1, 2, or 3")
    zero_mult = 2.0 if zero_stage in (1, 2) else 3.0
    zero_comm_gb = zero_mult * ((dp - 1) / dp) * (params_b * dtype_bytes)

    act_bytes = batch_size * seq_len * hidden_dim * dtype_bytes
    tp_allreduce_bytes = 2.0 * 2.0 * ((tp - 1) / tp) * act_bytes
    tp_allreduce_per_layer_mb = tp_allreduce_bytes / (1024**2)

    layer_flops_per_gpu = (24.0 * batch_size * seq_len * (hidden_dim**2)) / tp
    tp_comm_bytes_per_flop = tp_allreduce_bytes / layer_flops_per_gpu
    return {
        "zero_comm_gb": zero_comm_gb,
        "tp_allreduce_per_layer_mb": tp_allreduce_per_layer_mb,
        "tp_comm_bytes_per_flop": tp_comm_bytes_per_flop,
    }


def estimate_cluster_and_cost(
    params_b: float,
    train_tokens_t: float,
    target_days: float,
    gpu: GpuSpec,
    mfu: float,
    serving_goodput_tok_s: float,
) -> dict[str, float]:
    if (
        params_b <= 0
        or train_tokens_t <= 0
        or target_days <= 0
        or serving_goodput_tok_s <= 0
        or not (0.0 < mfu <= 1.0)
    ):
        raise ValueError("Invalid positive/MFU parameters")
    total_flops = 6.0 * (params_b * 1e9) * (train_tokens_t * 1e12)
    eff_flops_s = (gpu.peak_tflops * 1e12) * mfu
    required_train_gpus = float(math.ceil(total_flops / (target_days * 86400.0 * eff_flops_s)))
    train_cost_usd = required_train_gpus * target_days * 24.0 * gpu.usd_per_hour
    usd_per_1m_output_tokens = (gpu.usd_per_hour / (3600.0 * serving_goodput_tok_s)) * 1e6
    return {
        "required_train_gpus": required_train_gpus,
        "train_cost_usd": train_cost_usd,
        "usd_per_1m_output_tokens": usd_per_1m_output_tokens,
    }
