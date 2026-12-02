"""Stage 4 Lab (Kata Exercise): Colocated vs Chunked Prefill vs PD-Disaggregated Scheduler & Goodput.

运行验证：
  python scripts/run-labs.py --node chunked-pd-serving --mode exercise
核对参考答案：
  python scripts/run-labs.py --node chunked-pd-serving --mode solution
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ServingHardware:
    peak_tflops: float = 165.0
    hbm_bw_gb_s: float = 900.0
    weight_gb: float = 16.0
    num_params: float = 8e9
    kv_bytes_per_tok: int = 128 * 1024
    num_layers: int = 32
    hidden_dim: int = 4096
    rdma_bw_gb_s: float = 50.0


def estimate_step_latency_ms(
    hw: ServingHardware,
    *,
    n_dec: int,
    n_prefill_chunk: int,
    kv_prefix_len: int = 0,
    dec_avg_ctx: int = 1024,
) -> float:
    """First-order Roofline + Attention KV memory step latency model (milliseconds).

    Combine:
      1. Linear GEMM time = max(weight_gb / hbm_bw_gb_s, 2 * num_params * total_toks / (peak_tflops * 1e12))
      2. Attention time   = max((dec_kv_bytes + prefill_kv_bytes) / (hbm_bw_gb_s * 1e9),
                                prefill_attn_flops / (peak_tflops * 1e12))
         where prefill_kv_bytes = (kv_prefix_len + n_prefill_chunk) * kv_bytes_per_tok (if n_prefill_chunk > 0 else 0)
         and prefill_attn_flops = 2 * L * 2 * d * C * (kv_prefix_len + 0.5 * C).
    Return (t_gemm_s + t_attn_s) * 1e3.
    """
    # TODO(Kata): 按 Roofline 线性层耗时 + Attention KV 访存/算力耗时之和估算单步延迟 (ms)
    raise NotImplementedError("TODO(Kata): implement estimate_step_latency_ms")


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
      - "colocated": Monolithic prefill at `inject_step` blocks decode (`tpot = dt_pre + dt_dec`).
      - "chunked":   Split `prompt_len` into chunks of `chunk_size` piggybacking `n_dec` decodes;
                     accumulate `kv_tokens_read += prefill_done + c` to quantify KV re-read cost!
      - "pd_disagg": Prefill runs on separate node + KV transfer over `hw.rdma_bw_gb_s` (with optional
                     layerwise streaming hiding L-1 layers); Decode node suffers zero stall!

    Return dict with keys:
      "mode", "ttft_ms", "tpot_p50_ms", "tpot_p95_ms", "tpot_p99_ms", "kv_reread_factor", "tpot_samples_ms".
    """
    # TODO(Kata): 实现 colocated / chunked / pd_disagg 三种调度仿真，统计 TTFT、TPOT P50/P95/P99 与 KV 重读倍数
    raise NotImplementedError("TODO(Kata): implement simulate_interference")


def compute_goodput(
    request_metrics: list[tuple[float, float]],
    *,
    slo_ttft_ms: float,
    slo_tpot_ms: float,
    wall_s: float,
) -> dict:
    """Compute SLO-compliant goodput from `(ttft_ms, tpot_ms)` pairs over `wall_s` seconds.

    Return dict: {"total_requests", "good_requests", "goodput_ratio", "goodput_req_s"}.
    """
    # TODO(Kata): 统计同时满足 TTFT 与 TPOT SLO 的有效请求比例与 Goodput (req/s)
    raise NotImplementedError("TODO(Kata): implement compute_goodput")
