"""Stage 0C Reference Solution: Profiler Trace Timeline Analyzer, Sync Stall & Graph-Break Detector."""

from __future__ import annotations

from collections import defaultdict

GPU_CATEGORIES = {"kernel", "gpu_memcpy", "gpu_memset", "gpu_op"}
SYNC_PATTERNS = (
    "cudastreamsynchronize",
    "cudadevicesynchronize",
    "aten::item",
    "aten::_local_scalar_dense",
    "aten::nonzero",
)


def merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Merge overlapping or adjacent `[start, end]` intervals (ignores empty/invalid spans)."""
    valid = sorted((s, e) for s, e in intervals if e > s)
    if not valid:
        return []
    merged: list[list[float]] = [[valid[0][0], valid[0][1]]]
    for start, end in valid[1:]:
        if start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1][1] = end
        else:
            merged.append([start, end])
    return [(s, e) for s, e in merged]


def _classify_sync_cause(name: str) -> str | None:
    low = name.lower()
    if "cudamemcpy" in low and "async" not in low:
        return "synchronous_memcpy"
    for pat in SYNC_PATTERNS:
        if pat in low:
            if "item" in pat or "local_scalar" in pat:
                return "d2h_scalar_item_sync"
            if "nonzero" in pat:
                return "data_dependent_shape_sync"
            return "explicit_cuda_synchronize"
    return None


def detect_sync_stalls(events: list[dict], *, min_stall_us: float = 100.0) -> list[dict]:
    """Identify CPU-GPU synchronization stalls (`aten::item`, `cudaStreamSynchronize`, etc.).

    Returns hotspots sorted by descending `dur` (microseconds).
    """
    stalls: list[dict] = []
    for ev in events:
        if ev.get("ph") != "X":
            continue
        dur = float(ev.get("dur", 0.0))
        if dur < min_stall_us:
            continue
        name = str(ev.get("name", ""))
        cause = _classify_sync_cause(name)
        if cause is not None:
            stalls.append(
                {
                    "name": name,
                    "ts": float(ev.get("ts", 0.0)),
                    "dur": dur,
                    "cause": cause,
                }
            )
    stalls.sort(key=lambda item: (-item["dur"], item["ts"]))
    return stalls


def analyze_trace_timeline(events: list[dict], *, min_stall_us: float = 100.0) -> dict:
    """Parse Chrome/Perfetto JSON trace events to compute GPU utilization & launch-bubble ratio.

    Key invariant: overlapping multi-stream GPU kernels MUST be interval-merged before dividing
    by `total_span_us` so `gpu_utilization` never exceeds 1.0!
    """
    complete = [ev for ev in events if ev.get("ph") == "X" and float(ev.get("dur", 0.0)) > 0.0]
    if not complete:
        return {
            "total_span_us": 0.0,
            "gpu_active_us": 0.0,
            "raw_gpu_sum_us": 0.0,
            "gpu_utilization": 0.0,
            "launch_bubble_us": 0.0,
            "bubble_ratio": 0.0,
            "kernel_count": 0,
            "avg_kernel_dur_us": 0.0,
            "sync_stall_count": 0,
            "bottleneck_class": "empty",
        }

    min_ts = min(float(ev["ts"]) for ev in complete)
    max_end = max(float(ev["ts"]) + float(ev["dur"]) for ev in complete)
    total_span_us = max(0.0, max_end - min_ts)

    gpu_intervals: list[tuple[float, float]] = []
    raw_gpu_sum_us = 0.0
    for ev in complete:
        cat = str(ev.get("cat", "")).lower()
        if cat in GPU_CATEGORIES or cat.startswith("gpu"):
            ts = float(ev["ts"])
            dur = float(ev["dur"])
            gpu_intervals.append((ts, ts + dur))
            raw_gpu_sum_us += dur

    merged_gpu = merge_intervals(gpu_intervals)
    gpu_active_us = sum(e - s for s, e in merged_gpu)
    gpu_utilization = (gpu_active_us / total_span_us) if total_span_us > 0 else 0.0
    launch_bubble_us = max(0.0, total_span_us - gpu_active_us)
    bubble_ratio = (launch_bubble_us / total_span_us) if total_span_us > 0 else 0.0

    stalls = detect_sync_stalls(complete, min_stall_us=min_stall_us)
    stall_total_us = sum(s["dur"] for s in stalls)

    if total_span_us > 0 and (stall_total_us / total_span_us) >= 0.20:
        bottleneck_class = "sync_stalled"
    elif bubble_ratio >= 0.35:
        bottleneck_class = "cpu_launch_bound"
    else:
        bottleneck_class = "gpu_busy_bound"

    kernel_count = len(gpu_intervals)
    return {
        "total_span_us": round(total_span_us, 3),
        "gpu_active_us": round(gpu_active_us, 3),
        "raw_gpu_sum_us": round(raw_gpu_sum_us, 3),
        "gpu_utilization": round(gpu_utilization, 6),
        "launch_bubble_us": round(launch_bubble_us, 3),
        "bubble_ratio": round(bubble_ratio, 6),
        "kernel_count": kernel_count,
        "avg_kernel_dur_us": round(raw_gpu_sum_us / kernel_count, 3) if kernel_count else 0.0,
        "sync_stall_count": len(stalls),
        "bottleneck_class": bottleneck_class,
    }


def detect_graph_break_hotspots(
    break_events: list[dict],
    *,
    total_ops: int | None = None,
) -> dict:
    """Aggregate TorchDynamo graph-break records into ranked hotspots and fusion efficiency."""
    grouped: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    total_recompiles = 0

    for ev in break_events:
        loc = str(ev.get("location", "<unknown>"))
        reason = str(ev.get("reason", "unknown"))
        recomp = int(ev.get("recompiles", 0))
        grouped[(loc, reason)][0] += 1
        grouped[(loc, reason)][1] += recomp
        total_recompiles += recomp

    hotspots = [
        {"location": loc, "reason": reason, "count": cnt, "recompiles": recomp}
        for (loc, reason), (cnt, recomp) in grouped.items()
    ]
    hotspots.sort(key=lambda h: (-h["count"], -h["recompiles"], h["location"], h["reason"]))

    break_count = len(break_events)
    subgraph_count = break_count + 1
    if total_ops is not None and total_ops > 0:
        fusion_eff = max(0.0, min(1.0, (total_ops - break_count) / total_ops))
    else:
        fusion_eff = 1.0 / subgraph_count

    return {
        "break_count": break_count,
        "subgraph_count": subgraph_count,
        "total_recompiles": total_recompiles,
        "fusion_efficiency": round(fusion_eff, 6),
        "hotspots": hotspots,
    }


def estimate_fusion_speedup(
    num_ops: int,
    tensor_bytes: int,
    hbm_bw_gbps: float,
    launch_us: float = 15.0,
) -> dict[str, float | int]:
    """First-order HBM bandwidth + launch-overhead speedup model for fusing K elementwise ops.

    Traffic_eager = 2 * K * N,  Traffic_fused = 2 * N.
    T_eager = Traffic_eager / BW + K * t_launch,  T_fused = Traffic_fused / BW + t_launch.
    """
    if num_ops < 1 or tensor_bytes <= 0 or hbm_bw_gbps <= 0 or launch_us < 0:
        raise ValueError("Invalid fusion speedup parameters")

    eager_traffic = 2 * num_ops * tensor_bytes
    fused_traffic = 2 * tensor_bytes
    bytes_per_us = hbm_bw_gbps * 1000.0  # GB/s == 10^9 B/s == 10^3 B/us

    eager_us = (eager_traffic / bytes_per_us) + num_ops * launch_us
    fused_us = (fused_traffic / bytes_per_us) + launch_us
    return {
        "eager_traffic_bytes": eager_traffic,
        "fused_traffic_bytes": fused_traffic,
        "traffic_reduction": num_ops,
        "eager_us": round(eager_us, 4),
        "fused_us": round(fused_us, 4),
        "speedup": round(eager_us / fused_us, 4),
    }
