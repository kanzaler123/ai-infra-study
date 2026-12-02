"""Stage 3 Lab (Kata Exercise): Serving Benchmark Telemetry Analyzer & CUDA Graph Amortization Model.

运行验证：
  python scripts/run-labs.py --node vllm-sglang-lab --mode exercise
核对参考答案：
  python scripts/run-labs.py --node vllm-sglang-lab --mode solution
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RequestTrace:
    req_id: str
    arrive_s: float
    token_timestamps_s: list[float]


def percentile(values: list[float], q: float) -> float:
    """Linear-interpolated percentile (0 <= q <= 100), matching numpy.percentile."""
    # TODO(Kata): 排序 values 并按 pos = (q/100) * (n-1) 做线性插值返回分位数（空列表返回 0.0）
    raise NotImplementedError("TODO(Kata): implement percentile")


def analyze_serving_traces(
    traces: list[RequestTrace],
    *,
    slo_ttft_ms: float = 1000.0,
    slo_tpot_ms: float = 50.0,
) -> dict:
    """Compute TTFT/TPOT/ITL P50/P95/P99, output throughput, and SLO Goodput from request traces.

    Definitions:
      - TTFT (ms) = (ts[0] - arrive_s) * 1000
      - TPOT (ms) = ((ts[-1] - ts[0]) / (len(ts) - 1)) * 1000  (0.0 if len(ts) <= 1)
      - ITL (ms)  = each consecutive (ts[i+1] - ts[i]) * 1000 across all requests
      - wall_s    = max(last_ts) - min(arrive_s)
      - A request satisfies SLO iff ttft <= slo_ttft_ms AND tpot <= slo_tpot_ms.

    Return dict with keys:
      "num_requests", "wall_s", "output_throughput_tok_s", "qps",
      "goodput_ratio", "goodput_qps", "goodput_tok_s",
      "ttft_ms" ({"p50","p95","p99"}), "tpot_ms" ({"p50","p95","p99"}), "itl_ms" ({"p50","p95","p99"}).
    """
    # TODO(Kata): 从请求轨迹精确计算 TTFT/TPOT/ITL 分位数、总输出吞吐与满足双 SLO 的 Goodput
    raise NotImplementedError("TODO(Kata): implement analyze_serving_traces")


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

    Rules:
      - Pick smallest bucket >= batch_size from sorted(capture_buckets); None if batch_size > max bucket.
      - cpu_launch_ms = num_kernels * launch_overhead_us / 1000.0
      - eager_step_ms = max(gpu_step_ms, cpu_launch_ms) + 0.25 * min(gpu_step_ms, cpu_launch_ms)
      - If bucket found: graph_step_ms = gpu_step_ms + graph_launch_us / 1000.0,
        padding_ratio = (bucket - batch_size) / bucket.
      - Else fall back to eager_step_ms with padding_ratio = 0.0.
      - speedup = eager_step_ms / graph_step_ms.
    """
    # TODO(Kata): 选择离散 CUDA Graph Batch 桶并计算 Eager vs Graph 单步耗时、Padding 率与加速比
    raise NotImplementedError("TODO(Kata): implement model_cuda_graph_step")
