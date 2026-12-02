"""Stage 4 Lab (Reference Solution): Colocated vs Chunked Prefill vs PD-Disaggregated Scheduler & Goodput."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class ServingHardware:
    peak_tflops: float = 165.0           # Effective dense BF16 TFLOPS (e.g., RTX 4090)
    hbm_bw_gb_s: float = 900.0           # Effective HBM/GDDR bandwidth (GB/s)
    weight_gb: float = 16.0              # Model weight footprint (GB), e.g., 8B BF16
    num_params: float = 8e9
    kv_bytes_per_tok: int = 128 * 1024   # Llama-3-8B: 128 KiB/tok
    num_layers: int = 32
    hidden_dim: int = 4096
    rdma_bw_gb_s: float = 50.0           # 400G IB RDMA unidirectional (~50 GB/s)


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    xs = sorted(values)
    pos = (q / 100.0) * (len(xs) - 1)
    lo = int(pos)
    hi = min(len(xs) - 1, lo + 1)
    frac = pos - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def estimate_step_latency_ms(
    hw: ServingHardware,
    *,
    n_dec: int,
    n_prefill_chunk: int,
    kv_prefix_len: int = 0,
    dec_avg_ctx: int = 1024,
) -> float:
    """First-order Roofline + Attention KV memory step latency model (milliseconds)."""
    total_toks = n_dec + n_prefill_chunk
    if total_toks == 0:
        return 0.0
    gemm_mem_s = hw.weight_gb / hw.hbm_bw_gb_s
    gemm_comp_s = (2.0 * hw.num_params * total_toks) / (hw.peak_tflops * 1e12)
    t_gemm_s = max(gemm_mem_s, gemm_comp_s)

    dec_kv_bytes = n_dec * dec_avg_ctx * hw.kv_bytes_per_tok
    prefill_kv_bytes = (kv_prefix_len + n_prefill_chunk) * hw.kv_bytes_per_tok if n_prefill_chunk > 0 else 0
    prefill_attn_flops = (
        2.0 * hw.num_layers * 2.0 * hw.hidden_dim * n_prefill_chunk * (kv_prefix_len + 0.5 * n_prefill_chunk)
    )
    t_attn_s = max(
        (dec_kv_bytes + prefill_kv_bytes) / (hw.hbm_bw_gb_s * 1e9),
        prefill_attn_flops / (hw.peak_tflops * 1e12),
    )
    return (t_gemm_s + t_attn_s) * 1e3


def simulate_interference(
    hw: ServingHardware,
    *,
    mode: str,
    prompt_len: int = 16384,
    n_dec: int = 8,
    decode_steps: int = 60,
    inject_step: int = 10,
    chunk_size: int = 512,
    layerwise_stream: bool = True,
) -> dict:
    """Simulate 1 long-prompt injection into `n_dec` active decode streams under 3 architectures.

    Modes:
      - "colocated": Monolithic prefill stalls all decode streams for the full prefill duration.
      - "chunked":   Prefill split into `chunk_size` piggybacking `n_dec` decode tokens each step.
      - "pd_disagg": Dedicated Prefill node computes prompt + transfers KV over RDMA (layerwise
                     pipelining hides all but last layer when transfer <= compute); Decode node
                     runs uninterrupted with zero TPOT stall!
    """
    tpot_samples: list[float] = []
    ttft_ms = 0.0
    kv_tokens_read = 0

    if mode == "colocated":
        for step in range(decode_steps):
            dt_dec = estimate_step_latency_ms(hw, n_dec=n_dec, n_prefill_chunk=0)
            if step == inject_step:
                dt_pre = estimate_step_latency_ms(hw, n_dec=0, n_prefill_chunk=prompt_len, kv_prefix_len=0)
                ttft_ms = dt_pre
                kv_tokens_read = prompt_len
                tpot_samples.append(dt_pre + dt_dec)
            else:
                tpot_samples.append(dt_dec)
    elif mode == "chunked":
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        prefill_done = 0
        for step in range(decode_steps):
            if step >= inject_step and prefill_done < prompt_len:
                c = min(chunk_size, prompt_len - prefill_done)
                dt = estimate_step_latency_ms(hw, n_dec=n_dec, n_prefill_chunk=c, kv_prefix_len=prefill_done)
                ttft_ms += dt
                kv_tokens_read += prefill_done + c
                prefill_done += c
                tpot_samples.append(dt)
            else:
                dt_dec = estimate_step_latency_ms(hw, n_dec=n_dec, n_prefill_chunk=0)
                tpot_samples.append(dt_dec)
    elif mode == "pd_disagg":
        # Prefill runs on separate node; Decode node sees zero stall!
        dt_pre = estimate_step_latency_ms(hw, n_dec=0, n_prefill_chunk=prompt_len, kv_prefix_len=0)
        kv_total_bytes = prompt_len * hw.kv_bytes_per_tok
        xfer_total_ms = (kv_total_bytes / (hw.rdma_bw_gb_s * 1e9)) * 1e3
        if layerwise_stream:
            # Layer-wise async RDMA overlaps layers 0..L-2 with compute; exposes only max(compute, xfer_tail)
            per_layer_pre = dt_pre / hw.num_layers
            per_layer_xfer = xfer_total_ms / hw.num_layers
            exposed_xfer_ms = (
                per_layer_xfer
                if per_layer_xfer <= per_layer_pre
                else xfer_total_ms - (hw.num_layers - 1) * per_layer_pre
            )
            ttft_ms = dt_pre + max(0.0, exposed_xfer_ms)
        else:
            ttft_ms = dt_pre + xfer_total_ms
        kv_tokens_read = prompt_len
        dt_dec = estimate_step_latency_ms(hw, n_dec=n_dec, n_prefill_chunk=0)
        tpot_samples = [dt_dec for _ in range(decode_steps)]
    else:
        raise ValueError(f"Unsupported mode: {mode}")

    return {
        "mode": mode,
        "ttft_ms": ttft_ms,
        "tpot_p50_ms": _percentile(tpot_samples, 50),
        "tpot_p95_ms": _percentile(tpot_samples, 95),
        "tpot_p99_ms": _percentile(tpot_samples, 99),
        "kv_reread_factor": kv_tokens_read / max(1, prompt_len),
        "tpot_samples_ms": tpot_samples,
    }


def compute_goodput(
    request_metrics: list[tuple[float, float]],
    *,
    slo_ttft_ms: float,
    slo_tpot_ms: float,
    wall_s: float,
) -> dict:
    """Compute SLO-compliant goodput from a list of `(ttft_ms, tpot_ms)` pairs over `wall_s` seconds."""
    total = len(request_metrics)
    good = sum(1 for ttft, tpot in request_metrics if ttft <= slo_ttft_ms and tpot <= slo_tpot_ms)
    return {
        "total_requests": total,
        "good_requests": good,
        "goodput_ratio": good / max(1, total),
        "goodput_req_s": good / max(1e-9, wall_s),
    }
