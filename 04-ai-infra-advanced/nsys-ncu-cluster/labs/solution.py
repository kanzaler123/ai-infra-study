"""Stage 4 Lab (Reference Solution): Automated Nsight Systems/Compute Trace & Kernel Anti-Pattern Clinic."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TraceEvent:
    name: str
    stream: str
    category: str       # "compute", "nccl", "cuda_api", "h2d"
    start_us: float
    dur_us: float

    @property
    def end_us(self) -> float:
        return self.start_us + self.dur_us


@dataclass(frozen=True)
class KernelMetrics:
    name: str
    dur_us: float
    compute_sol_pct: float
    memory_sol_pct: float
    global_load_eff_pct: float
    warp_stall_top: str


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    merged = [ordered[0]]
    for s, e in ordered[1:]:
        ps, pe = merged[-1]
        if s <= pe:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def interval_union_duration(intervals: list[tuple[float, float]]) -> float:
    """Total non-overlapping duration covered by a list of `(start, end)` intervals."""
    return sum(max(0.0, e - s) for s, e in _merge_intervals(intervals))


def interval_overlap_duration(
    a_intervals: list[tuple[float, float]],
    b_intervals: list[tuple[float, float]],
) -> float:
    """Exact overlapped duration between two sets of `(start, end)` intervals."""
    ma = _merge_intervals(a_intervals)
    mb = _merge_intervals(b_intervals)
    i = j = 0
    overlap = 0.0
    while i < len(ma) and j < len(mb):
        lo = max(ma[i][0], mb[j][0])
        hi = min(ma[i][1], mb[j][1])
        if hi > lo:
            overlap += hi - lo
        if ma[i][1] < mb[j][1]:
            i += 1
        else:
            j += 1
    return overlap


def diagnose_trace_antipatterns(
    events: list[TraceEvent],
    kernels: list[KernelMetrics],
) -> dict:
    """Diagnose 4 classic GPU performance anti-patterns from nsys trace events & ncu kernel metrics.

    Detects:
      1. "host_device_sync_stall": sync API calls (`cudaStreamSynchronize` / `cudaDeviceSynchronize`)
         totaling >= 15% of trace wall time (or >= 3 sync stalls with GPU idle ratio >= 25%).
      2. "launch_bound_tiny_kernels": >= 10 compute kernels with median duration < 15 us and
         inter-kernel GPU idle ratio >= 20%.
      3. "uncoalesced_hbm_low_throughput": any kernel with `global_load_eff_pct < 50.0` (strided HBM access).
      4. "unoverlapped_nccl_comm_bubble": NCCL stream duration > 0 with exposed (non-overlapped with compute)
         fraction >= 50%.
    """
    findings: list[str] = []
    recommendations: dict[str, str] = {}

    compute_evs = [e for e in events if e.category == "compute"]
    nccl_evs = [e for e in events if e.category == "nccl"]
    sync_evs = [
        e
        for e in events
        if e.category == "cuda_api" and ("Synchronize" in e.name or "sync" in e.name.lower())
    ]

    all_starts = [e.start_us for e in events] or [0.0]
    all_ends = [e.end_us for e in events] or [1.0]
    wall_us = max(1e-6, max(all_ends) - min(all_starts))

    compute_intervals = [(e.start_us, e.end_us) for e in compute_evs]
    nccl_intervals = [(e.start_us, e.end_us) for e in nccl_evs]
    gpu_busy_us = interval_union_duration(compute_intervals + nccl_intervals)
    gpu_idle_ratio = max(0.0, 1.0 - gpu_busy_us / wall_us)

    # 1. Host-Device Sync Stall
    sync_total_us = interval_union_duration([(e.start_us, e.end_us) for e in sync_evs])
    sync_ratio = sync_total_us / wall_us
    if sync_evs and (sync_ratio >= 0.15 or (len(sync_evs) >= 3 and gpu_idle_ratio >= 0.25)):
        findings.append("host_device_sync_stall")
        recommendations["host_device_sync_stall"] = (
            "Remove per-step .item()/print()/cudaStreamSynchronize from hot loops; accumulate on GPU and sync every N steps."
        )

    # 2. Launch-Bound Tiny Kernels
    comp_durs = sorted(e.dur_us for e in compute_evs)
    median_kernel_us = comp_durs[len(comp_durs) // 2] if comp_durs else 0.0
    if len(compute_evs) >= 10 and median_kernel_us < 15.0 and gpu_idle_ratio >= 0.20:
        findings.append("launch_bound_tiny_kernels")
        recommendations["launch_bound_tiny_kernels"] = (
            "Fuse tiny elementwise kernels with torch.compile / Triton and capture steady-state decode with CUDA Graph."
        )

    # 3. Uncoalesced HBM Low-Throughput
    uncoalesced_kernels = [k.name for k in kernels if k.global_load_eff_pct < 50.0]
    if uncoalesced_kernels:
        findings.append("uncoalesced_hbm_low_throughput")
        recommendations["uncoalesced_hbm_low_throughput"] = (
            f"Fix strided global memory access in {uncoalesced_kernels}: map threadIdx.x to contiguous dim or stage via Shared Memory."
        )

    # 4. Unoverlapped NCCL Comm Bubble
    nccl_total_us = interval_union_duration(nccl_intervals)
    nccl_overlap_us = interval_overlap_duration(nccl_intervals, compute_intervals)
    nccl_exposed_ratio = (
        (nccl_total_us - nccl_overlap_us) / nccl_total_us if nccl_total_us > 0.0 else 0.0
    )
    if nccl_total_us > 0.0 and nccl_exposed_ratio >= 0.50:
        findings.append("unoverlapped_nccl_comm_bubble")
        recommendations["unoverlapped_nccl_comm_bubble"] = (
            "Move NCCL collectives to a dedicated async comm stream, enable gradient bucketing / FSDP2 prefetching, or check stragglers."
        )

    return {
        "findings": findings,
        "recommendations": recommendations,
        "metrics": {
            "wall_us": wall_us,
            "gpu_idle_ratio": gpu_idle_ratio,
            "sync_count": len(sync_evs),
            "sync_ratio": sync_ratio,
            "compute_kernel_count": len(compute_evs),
            "median_compute_kernel_us": median_kernel_us,
            "uncoalesced_kernels": uncoalesced_kernels,
            "nccl_total_us": nccl_total_us,
            "nccl_exposed_ratio": nccl_exposed_ratio,
        },
    }
