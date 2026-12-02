"""Stage 5 Lab (Exercise): Back-of-the-Envelope AI Infra Quantitative Calculator Library.

Complete all TODO functions below so `test_correctness.py` passes!
Run:
    python scripts/run-labs.py --node infra-sys-design
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelSpec:
    """Transformer model dimensions needed for quantitative Infra sizing."""

    name: str
    params_b: float  # Billions of parameters (e.g. 70.6 for Llama-3-70B)
    layers: int
    n_kv_heads: int
    head_dim: int


@dataclass(frozen=True)
class GpuSpec:
    """Accelerator hardware specifications."""

    name: str
    hbm_gb: float
    hbm_bw_tbps: float  # Memory bandwidth in TB/s (e.g. 3.35 for H100 SXM)
    peak_tflops: float  # Dense compute peak in TFLOPS (e.g. 989 for H100 BF16)
    usd_per_hour: float = 2.5


def kv_bytes_per_token(model: ModelSpec, kv_dtype_bytes: int = 2) -> int:
    """Exact KV Cache bytes per token across all layers (GQA-aware):

        2 * layers * n_kv_heads * head_dim * kv_dtype_bytes

    Raise `ValueError` if `kv_dtype_bytes <= 0`.
    """
    raise NotImplementedError("TODO: implement kv_bytes_per_token")


def max_kv_concurrency(
    model: ModelSpec,
    gpu: GpuSpec,
    seq_len: int,
    tp: int = 1,
    weight_bytes: float = 2.0,
    kv_dtype_bytes: int = 2,
    hbm_usable_ratio: float = 0.85,
) -> int:
    """Maximum concurrent sequences of length `seq_len` fitting in TP-sharded HBM.

    Formula (matching `infra-sys-design` cheatsheet):
      - `weight_gb_per_gpu = (model.params_b * weight_bytes) / tp`
      - `usable_kv_gb_per_gpu = max(0.0, gpu.hbm_gb * hbm_usable_ratio - weight_gb_per_gpu)`
      - `kv_gb_per_seq = (kv_bytes_per_token(model, kv_dtype_bytes) * seq_len) / (1024 ** 3)`
      - Return `int((usable_kv_gb_per_gpu * tp) // kv_gb_per_seq)`
    Validate `seq_len > 0` and `tp >= 1`.
    """
    raise NotImplementedError("TODO: implement max_kv_concurrency")


def roofline_critical_batch(gpu: GpuSpec, weight_bytes: float = 2.0) -> tuple[float, float]:
    """Compute `(ridge_arithmetic_intensity, critical_batch_size)` for autoregressive Decode.

    Formulas:
      - `ridge_ai = gpu.peak_tflops / gpu.hbm_bw_tbps`  (FLOPs / Byte)
      - `critical_batch = (weight_bytes * ridge_ai) / 2.0`
    Validate `gpu.hbm_bw_tbps > 0` and `weight_bytes > 0`.
    """
    raise NotImplementedError("TODO: implement roofline_critical_batch")


def littles_law_concurrency(arrival_qps: float, mean_latency_s: float) -> float:
    """Compute average in-flight concurrency via Little's Law: `L = arrival_qps * mean_latency_s`.

    Raise `ValueError` if either input is negative.
    """
    raise NotImplementedError("TODO: implement littles_law_concurrency")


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
    """Quantify ZeRO Ring-AllReduce / AllGather traffic and per-layer TP communication ratio.

    Requirements:
    - Validate `dp >= 1`, `tp >= 1`, and `zero_stage in (1, 2, 3)`.
    - `zero_multiplier = 2.0 if zero_stage in (1, 2) else 3.0`
    - `zero_comm_gb = zero_multiplier * ((dp - 1) / dp) * (params_b * dtype_bytes)`
    - Each Transformer layer runs 2 TP AllReduces (Attention + MLP) on activation tensor
      of `act_bytes = batch_size * seq_len * hidden_dim * dtype_bytes`; each Ring-AllReduce
      transfers `2 * ((tp - 1) / tp) * act_bytes` per GPU:
      `tp_allreduce_per_layer_mb = (2 * 2 * ((tp - 1) / tp) * act_bytes) / (1024 ** 2)`
    - Approximate per-layer dense FLOPs per TP shard:
      `layer_flops_per_gpu = (24.0 * batch_size * seq_len * (hidden_dim ** 2)) / tp`
    - `tp_comm_bytes_per_flop = (tp_allreduce_per_layer_mb * (1024 ** 2)) / layer_flops_per_gpu`
    - Return dict with keys:
      `"zero_comm_gb"`, `"tp_allreduce_per_layer_mb"`, `"tp_comm_bytes_per_flop"`.
    """
    raise NotImplementedError("TODO: implement zero_and_tp_comm_analysis")


def estimate_cluster_and_cost(
    params_b: float,
    train_tokens_t: float,
    target_days: float,
    gpu: GpuSpec,
    mfu: float,
    serving_goodput_tok_s: float,
) -> dict[str, float]:
    """Estimate training cluster GPU count, training dollar cost, and serving $/1M output tokens.

    Formulas:
      - Total training FLOPs: `total_flops = 6.0 * (params_b * 1e9) * (train_tokens_t * 1e12)`
      - Effective FLOPs/GPU/sec: `eff_flops_s = (gpu.peak_tflops * 1e12) * mfu`
      - `required_train_gpus = float(math.ceil(total_flops / (target_days * 86400.0 * eff_flops_s)))`
      - `train_cost_usd = required_train_gpus * target_days * 24.0 * gpu.usd_per_hour`
      - `usd_per_1m_output_tokens = (gpu.usd_per_hour / (3600.0 * serving_goodput_tok_s)) * 1e6`
    Validate all numerical inputs are strictly positive and `0 < mfu <= 1.0`.
    """
    raise NotImplementedError("TODO: implement estimate_cluster_and_cost")
