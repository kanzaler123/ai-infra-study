"""Stage 3 Lab (Reference Solution): Serving Benchmark Telemetry Analyzer & CUDA Graph Amortization Model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RequestTrace:
    req_id: str
    arrive_s: float
    token_timestamps_s: list[float]


def percentile(values: list[float], q: float) -> float:
    """Linear-interpolated percentile (0 <= q <= 100), matching numpy.percentile."""
    if not values:
        return 0.0
    xs = sorted(values)
    if len(xs) == 1:
        return float(xs[0])
    pos = (q / 100.0) * (len(xs) - 1)
    lo = int(pos)
    hi = min(len(xs) - 1, lo + 1)
    frac = pos - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def analyze_serving_traces(
    traces: list[RequestTrace],
    *,
    slo_ttft_ms: float = 1000.0,
    slo_tpot_ms: float = 50.0,
) -> dict:
    """Compute TTFT/TPOT/ITL P50/P95/P99, output throughput, and SLO Goodput from traces."""
    if not traces:
        raise ValueError("traces must be non-empty")

    ttfts_ms: list[float] = []
    tpots_ms: list[float] = []
    itls_ms: list[float] = []
    total_output_tokens = 0
    good_reqs = 0
    good_output_tokens = 0

    t_start = min(r.arrive_s for r in traces)
    t_end = max(r.token_timestamps_s[-1] for r in traces if r.token_timestamps_s)
    wall_s = max(1e-9, t_end - t_start)

    for r in traces:
        ts = r.token_timestamps_s
        if not ts:
            continue
        ttft = (ts[0] - r.arrive_s) * 1000.0
        ttfts_ms.append(ttft)
        if len(ts) > 1:
            tpot = ((ts[-1] - ts[0]) / (len(ts) - 1)) * 1000.0
            for a, b in zip(ts[:-1], ts[1:]):
                itls_ms.append((b - a) * 1000.0)
        else:
            tpot = 0.0
        tpots_ms.append(tpot)
        total_output_tokens += len(ts)
        if ttft <= slo_ttft_ms and tpot <= slo_tpot_ms:
            good_reqs += 1
            good_output_tokens += len(ts)

    n = len(ttfts_ms)
    return {
        "num_requests": n,
        "wall_s": wall_s,
        "output_throughput_tok_s": total_output_tokens / wall_s,
        "qps": n / wall_s,
        "goodput_ratio": good_reqs / max(1, n),
        "goodput_qps": good_reqs / wall_s,
        "goodput_tok_s": good_output_tokens / wall_s,
        "ttft_ms": {
            "p50": percentile(ttfts_ms, 50),
            "p95": percentile(ttfts_ms, 95),
            "p99": percentile(ttfts_ms, 99),
        },
        "tpot_ms": {
            "p50": percentile(tpots_ms, 50),
            "p95": percentile(tpots_ms, 95),
            "p99": percentile(tpots_ms, 99),
        },
        "itl_ms": {
            "p50": percentile(itls_ms, 50),
            "p95": percentile(itls_ms, 95),
            "p99": percentile(itls_ms, 99),
        },
    }


def model_cuda_graph_step(
    *,
    batch_size: int,
    gpu_step_ms: float,
    num_kernels: int = 250,
    launch_overhead_us: float = 20.0,
    graph_launch_us: float = 15.0,
    capture_buckets: tuple[int, ...] = (1, 2, 4, 8, 16, 24, 32, 48, 64, 128),
) -> dict:
    """Model Eager vs CUDA Graph decode step latency, speedup, and bucket padding overhead.

    - Eager mode pays per-kernel CPU dispatch overhead `num_kernels * launch_overhead_us / 1000.0`
      which stalls GPU execution when gpu_step_ms is small (modeled as exposed CPU launch + GPU work
      or max(gpu_step_ms, cpu_launch_ms) + residual bubble). Here we use the clean first-order model:
        cpu_launch_ms = num_kernels * launch_overhead_us / 1000.0
        eager_ms = max(gpu_step_ms, cpu_launch_ms) + min(gpu_step_ms, cpu_launch_ms) * 0.25
        (capturing partial async overlap while exposing launch bubbles for tiny kernels)
      Wait: when `gpu_step_ms` scales linearly with padded bucket in compute-bound or stays flat in
      memory-bound, let's keep the exact formula transparent:
        graph_ms = gpu_step_ms + graph_launch_us / 1000.0
    """
    bucket = next((b for b in sorted(capture_buckets) if b >= batch_size), None)
    use_graph = bucket is not None
    cpu_launch_ms = (num_kernels * launch_overhead_us) / 1000.0
    # First-order eager latency: CPU dispatch bottleneck + exposed inter-kernel bubbles
    eager_ms = max(gpu_step_ms, cpu_launch_ms) + 0.25 * min(gpu_step_ms, cpu_launch_ms)
    if use_graph:
        graph_ms = gpu_step_ms + (graph_launch_us / 1000.0)
        padding_ratio = (bucket - batch_size) / bucket
    else:
        graph_ms = eager_ms
        padding_ratio = 0.0

    return {
        "batch_size": batch_size,
        "selected_bucket": bucket,
        "padding_ratio": padding_ratio,
        "cpu_launch_ms": cpu_launch_ms,
        "eager_step_ms": eager_ms,
        "graph_step_ms": graph_ms,
        "speedup": eager_ms / max(1e-9, graph_ms),
    }
