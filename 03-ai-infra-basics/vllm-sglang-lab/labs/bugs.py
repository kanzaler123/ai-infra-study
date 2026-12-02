"""Stage 3 Fault-Injection Drills: Serving Throughput Illusion & Enforcing Eager Mode."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import RequestTrace, analyze_serving_traces, model_cuda_graph_step


def drill_1_high_throughput_zero_goodput_cliff() -> None:
    """Fault 1: Overloaded server boasts high total tok/s while queuing drives TTFT past SLO (Goodput=0!)."""
    print("=== Drill 1: 过载排队雪崩——总吞吐虚高但 Goodput 归零 ===")
    # Healthy concurrency: TTFT=180ms, TPOT=22ms, 20 tokens/req
    healthy_traces = [
        RequestTrace(f"ok-{i}", arrive_s=i * 0.1, token_timestamps_s=[i * 0.1 + 0.18 + k * 0.022 for k in range(20)])
        for i in range(10)
    ]
    # Overloaded concurrency: 2.5x higher raw tok/s, but queuing pushes TTFT to 3.2s (> 1.0s SLO)!
    overloaded_traces = [
        RequestTrace(f"bad-{i}", arrive_s=i * 0.02, token_timestamps_s=[i * 0.02 + 3.2 + k * 0.045 for k in range(20)])
        for i in range(40)
    ]
    ok = analyze_serving_traces(healthy_traces, slo_ttft_ms=1000.0, slo_tpot_ms=50.0)
    bad = analyze_serving_traces(overloaded_traces, slo_ttft_ms=1000.0, slo_tpot_ms=50.0)

    print(f"  [健康并发] Thr={ok['output_throughput_tok_s']:6.1f} tok/s | TTFT P95={ok['ttft_ms']['p95']:6.1f} ms | Goodput={ok['goodput_ratio']*100:5.1f}%")
    print(f"  [过载悬崖] Thr={bad['output_throughput_tok_s']:6.1f} tok/s | TTFT P95={bad['ttft_ms']['p95']:6.1f} ms | Goodput={bad['goodput_ratio']*100:5.1f}% (全部违约!)")
    assert bad["output_throughput_tok_s"] > ok["output_throughput_tok_s"]
    assert ok["goodput_ratio"] == 1.0 and bad["goodput_ratio"] == 0.0
    print("  [根治] 永远用双 SLO (TTFT + TPOT) Goodput 寻找帕累托拐点，切忌盲目看裸 tokens/s。\n")


def drill_2_enforce_eager_in_production_low_batch() -> None:
    """Fault 2: Accidentally leaving `--enforce-eager` on in production severely hurts low-batch decode."""
    print("=== Drill 2: 线上误留 --enforce-eager 导致小并发 Decode 白白损失近半速度 ===")
    low_b = model_cuda_graph_step(batch_size=1, gpu_step_ms=4.5, num_kernels=260, launch_overhead_us=22.0)
    high_b = model_cuda_graph_step(batch_size=64, gpu_step_ms=45.0, num_kernels=260, launch_overhead_us=22.0)

    print(f"  [B=1  小并发] Eager={low_b['eager_step_ms']:.2f} ms vs Graph={low_b['graph_step_ms']:.2f} ms -> CUDA Graph 提速 {low_b['speedup']:.2f}x!")
    print(f"  [B=64 大并发] Eager={high_b['eager_step_ms']:.2f} ms vs Graph={high_b['graph_step_ms']:.2f} ms -> CUDA Graph 提速 {high_b['speedup']:.2f}x (已被 GPU 计算隐藏)")
    assert low_b["speedup"] > 1.4
    assert high_b["speedup"] < 1.1
    print("  [根治] 生产环境务必启用 CUDA Graph / Piecewise CUDA Graph，仅在排障时临时开 --enforce-eager。\n")


if __name__ == "__main__":
    drill_1_high_throughput_zero_goodput_cliff()
    drill_2_enforce_eager_in_production_low_batch()
    print("All Serving Benchmark fault drills completed cleanly.")
