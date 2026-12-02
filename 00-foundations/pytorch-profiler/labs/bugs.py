"""Fault-Injection Drill for `pytorch-profiler`.

Demonstrates two real-world profiling & compilation traps (runs pure CPU, zero GPU needed):
  1. Summing raw overlapping multi-stream kernel durations -> bogus >100% GPU utilization!
  2. Data-dependent `if h.sum() > 0:` causing TorchDynamo Graph Breaks & destroying 5x fusion speedup.

Run directly:
    python scripts/run-labs.py --node pytorch-profiler --mode bugs
"""

from __future__ import annotations

from solution import analyze_trace_timeline, detect_graph_break_hotspots, estimate_fusion_speedup


def drill_unmerged_multistream_utilization() -> None:
    print("=== [Bug 1] Summing raw multi-stream kernel durations reports bogus >100% GPU utilization ===")
    # Stream 0 (compute) and Stream 1 (NCCL AllReduce) overlap heavily inside a 100us window
    events = [
        {"name": "gemm_s0", "cat": "kernel", "ph": "X", "ts": 0, "dur": 80},
        {"name": "nccl_s1", "cat": "kernel", "ph": "X", "ts": 10, "dur": 80},
        {"name": "cpu_wait", "cat": "cpu_op", "ph": "X", "ts": 0, "dur": 100},
    ]
    res = analyze_trace_timeline(events)
    buggy_util = res["raw_gpu_sum_us"] / res["total_span_us"]
    fixed_util = res["gpu_utilization"]

    print(f"  BUGGY raw sum / span  = {buggy_util*100:5.1f}%  <- impossible >100% GPU utilization!")
    print(f"  FIXED merged interval = {fixed_util*100:5.1f}%  (active={res['gpu_active_us']}us / span={res['total_span_us']}us)\n")
    assert buggy_util > 1.0
    assert fixed_util == 0.9


def drill_graph_break_destroys_fusion() -> None:
    print("=== [Bug 2] Data-dependent `if h.sum() > 0:` Graph Break breaks 5-op Triton fusion ===")
    fused = estimate_fusion_speedup(num_ops=5, tensor_bytes=256_000_000, hbm_bw_gbps=1000.0, launch_us=15.0)
    # 2 graph breaks chop the 5-op chain into 3 tiny subgraphs -> loses cross-break fusion + adds D2H sync!
    breaks = [
        {"location": "swiglu.py:18", "reason": "Tensor.item() / data-dependent if h.sum() > 0", "recompiles": 1},
        {"location": "swiglu.py:21", "reason": "print(h.shape) logging inside forward", "recompiles": 0},
    ]
    gb = detect_graph_break_hotspots(breaks, total_ops=5)
    # Broken into 3 subgraphs: must flush/reload intermediate activations across each break (3x HBM R/W instead of 1x)
    broken_traffic_bytes = 2 * gb["subgraph_count"] * 256_000_000
    print(
        f"  CLEAN fullgraph=True : 1 fused kernel | HBM traffic = {fused['fused_traffic_bytes']/1e6:.0f} MB "
        f"| speedup = {fused['speedup']:.2f}x"
    )
    print(
        f"  BUGGY {gb['break_count']} Graph Breaks : {gb['subgraph_count']} split subgraphs | "
        f"HBM traffic inflated to {broken_traffic_bytes/1e6:.0f} MB ({gb['subgraph_count']}x worse!)"
    )
    print(f"  Top Graph Break hotspot: {gb['hotspots'][0]}")
    assert broken_traffic_bytes == 3 * fused["fused_traffic_bytes"]


if __name__ == "__main__":
    drill_unmerged_multistream_utilization()
    drill_graph_break_destroys_fusion()
    print("\nAll pytorch-profiler fault-injection drills observed and verified.")
