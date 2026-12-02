"""Stage 4 Fault-Injection Drills: Fake 99% GPU-Util Illusion & Serialized NCCL Bubble."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import KernelMetrics, TraceEvent, diagnose_trace_antipatterns


def drill_1_nvidia_smi_99_percent_util_hides_uncoalesced_and_sync_bugs() -> None:
    """Fault 1: Uncoalesced kernel runs continuously (nvidia-smi says 99%!) while real SOL throughput is <15%."""
    print("=== Drill 1: nvidia-smi 报 99% 利用率，实则深陷非合并访存与同步空泡 ===")
    events = [
        TraceEvent("naive_strided_gemm", "stream0", "compute", 0.0, 200.0),
        TraceEvent("cudaStreamSynchronize", "cpu", "cuda_api", 200.0, 120.0),
        TraceEvent("naive_strided_gemm", "stream0", "compute", 320.0, 200.0),
        TraceEvent("cudaStreamSynchronize", "cpu", "cuda_api", 520.0, 120.0),
    ]
    kernels = [
        KernelMetrics(
            name="naive_strided_gemm",
            dur_us=200.0,
            compute_sol_pct=9.5,
            memory_sol_pct=14.0,
            global_load_eff_pct=12.5,
            warp_stall_top="Stall Long Scoreboard",
        )
    ]
    diag = diagnose_trace_antipatterns(events, kernels)
    print(f"  命中反模式 = {diag['findings']}")
    print(f"  GPU 空泡率 = {diag['metrics']['gpu_idle_ratio']*100:.1f}% | 同步占比 = {diag['metrics']['sync_ratio']*100:.1f}% | 病灶 Kernel = {diag['metrics']['uncoalesced_kernels']}")
    assert "host_device_sync_stall" in diag["findings"]
    assert "uncoalesced_hbm_low_throughput" in diag["findings"]
    print("  [根治] 绝不轻信 nvidia-smi GPU-Util，用 nsys 抓时间线同步空泡 + ncu 看 SOL% 与 Global Load Sector 效率。\n")


def drill_2_launch_bound_tiny_kernels_and_unoverlapped_nccl() -> None:
    """Fault 2: 20 tiny unfused kernels + serialized NCCL AllReduce kill training MFU."""
    print("=== Drill 2: 零碎小算子 Launch-bound + 串行 NCCL 通信气泡双杀 MFU ===")
    # 20 tiny 4us kernels spaced 25us apart (CPU dispatch gap = 21us each!) + 300us serial NCCL at end
    events = [TraceEvent(f"elem_{i}", "stream0", "compute", i * 25.0, 4.0) for i in range(20)]
    events.append(TraceEvent("ncclKernel_AllReduce", "comm_stream", "nccl", 500.0, 300.0))

    diag = diagnose_trace_antipatterns(events, kernels=[])
    print(f"  命中反模式 = {diag['findings']}")
    print(f"  中位算子耗时 = {diag['metrics']['median_compute_kernel_us']:.1f} us | NCCL 暴露占比 = {diag['metrics']['nccl_exposed_ratio']*100:.1f}%")
    assert "launch_bound_tiny_kernels" in diag["findings"]
    assert "unoverlapped_nccl_comm_bubble" in diag["findings"]

    # Fix: fused compute (400us) overlapped on separate stream with 300us NCCL -> clean!
    fixed_events = [
        TraceEvent("fused_gemm_bwd", "stream0", "compute", 0.0, 400.0),
        TraceEvent("ncclKernel_AllReduce", "comm_stream", "nccl", 50.0, 300.0),
    ]
    fixed_diag = diagnose_trace_antipatterns(fixed_events, kernels=[])
    print(f"  [修复后重叠] 命中反模式 = {fixed_diag['findings']} | NCCL 暴露占比 = {fixed_diag['metrics']['nccl_exposed_ratio']*100:.1f}%")
    assert fixed_diag["findings"] == []
    print("  [根治] 用 torch.compile / CUDA Graph 消除小算子气泡，并在独立 NCCL 流上做梯度分桶异步重叠。\n")


if __name__ == "__main__":
    drill_1_nvidia_smi_99_percent_util_hides_uncoalesced_and_sync_bugs()
    drill_2_launch_bound_tiny_kernels_and_unoverlapped_nccl()
    print("All Nsight Profiling & Cluster fault drills completed cleanly.")
