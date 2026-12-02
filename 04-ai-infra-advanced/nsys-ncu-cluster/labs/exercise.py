"""Stage 4 Lab (Kata Exercise): Automated Nsight Systems/Compute Trace & Kernel Anti-Pattern Clinic.

运行验证：
  python scripts/run-labs.py --node nsys-ncu-cluster --mode exercise
核对参考答案：
  python scripts/run-labs.py --node nsys-ncu-cluster --mode solution
"""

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


def interval_union_duration(intervals: list[tuple[float, float]]) -> float:
    """Compute exact union duration of potentially overlapping `(start, end)` time intervals."""
    # TODO(Kata): 排序并合并重叠时间区间，返回并集总时长
    raise NotImplementedError("TODO(Kata): implement interval_union_duration")


def interval_overlap_duration(
    a_intervals: list[tuple[float, float]],
    b_intervals: list[tuple[float, float]],
) -> float:
    """Compute exact overlapped duration between two sets of `(start, end)` time intervals."""
    # TODO(Kata): 合并两组区间后用双指针计算精确重叠时长（用于衡量 NCCL 通信与计算流的重叠率）
    raise NotImplementedError("TODO(Kata): implement interval_overlap_duration")


def diagnose_trace_antipatterns(
    events: list[TraceEvent],
    kernels: list[KernelMetrics],
) -> dict:
    """Diagnose 4 classic GPU performance anti-patterns from nsys trace events & ncu kernel metrics.

    Detection rules:
      1. "host_device_sync_stall": cuda_api sync events (`Synchronize`/`sync` in name) covering >= 15%
         of wall_us OR (>= 3 sync events and gpu_idle_ratio >= 25%).
      2. "launch_bound_tiny_kernels": >= 10 compute events with median dur_us < 15.0 and gpu_idle_ratio >= 20%.
      3. "uncoalesced_hbm_low_throughput": any KernelMetrics with `global_load_eff_pct < 50.0`.
      4. "unoverlapped_nccl_comm_bubble": nccl_total_us > 0 and `(nccl_total_us - nccl_overlap_us) / nccl_total_us >= 0.50`.

    Return dict with:
      - "findings": list of triggered bug tags
      - "recommendations": dict mapping each triggered tag to an actionable fix string
      - "metrics": dict containing "wall_us", "gpu_idle_ratio", "sync_count", "sync_ratio",
        "compute_kernel_count", "median_compute_kernel_us", "uncoalesced_kernels",
        "nccl_total_us", "nccl_exposed_ratio".
    """
    # TODO(Kata): 实现四大 nsys/ncu 性能反模式（隐式同步、零碎小核、非合并访存、未重叠 NCCL 气泡）自动诊断器
    raise NotImplementedError("TODO(Kata): implement diagnose_trace_antipatterns")
