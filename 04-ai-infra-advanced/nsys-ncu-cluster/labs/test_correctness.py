import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

TraceEvent = mod.TraceEvent
KernelMetrics = mod.KernelMetrics
interval_union_duration = mod.interval_union_duration
interval_overlap_duration = mod.interval_overlap_duration
diagnose_trace_antipatterns = mod.diagnose_trace_antipatterns


class TestNsysNcuClinic(unittest.TestCase):
    def test_interval_union_and_overlap_exact_geometry(self):
        a = [(0.0, 10.0), (5.0, 20.0), (30.0, 40.0)]
        b = [(15.0, 35.0)]
        self.assertAlmostEqual(interval_union_duration(a), 30.0, places=6)
        # Overlap with [15,35]: [15,20] (5) + [30,35] (5) = 10
        self.assertAlmostEqual(interval_overlap_duration(a, b), 10.0, places=6)

    def test_detects_all_four_classic_antipatterns(self):
        # 1) Host-device sync stall + 2) Launch-bound tiny kernels + 4) Unoverlapped NCCL
        events = [TraceEvent(f"tiny_{i}", "compute", "compute", i * 20.0, 4.0) for i in range(12)]
        events.extend(
            [
                TraceEvent("cudaStreamSynchronize", "cpu", "cuda_api", 240.0, 120.0),
                TraceEvent("ncclKernel_AllReduce", "nccl", "nccl", 360.0, 200.0),
            ]
        )
        # 3) Uncoalesced HBM kernel
        kernels = [
            KernelMetrics(
                name="strided_col_sum",
                dur_us=180.0,
                compute_sol_pct=12.0,
                memory_sol_pct=18.0,
                global_load_eff_pct=25.0,
                warp_stall_top="Stall Long Scoreboard",
            )
        ]
        res = diagnose_trace_antipatterns(events, kernels)
        self.assertEqual(
            set(res["findings"]),
            {
                "host_device_sync_stall",
                "launch_bound_tiny_kernels",
                "uncoalesced_hbm_low_throughput",
                "unoverlapped_nccl_comm_bubble",
            },
        )
        self.assertAlmostEqual(res["metrics"]["nccl_exposed_ratio"], 1.0, places=5)
        self.assertEqual(res["metrics"]["uncoalesced_kernels"], ["strided_col_sum"])

    def test_healthy_overlapped_trace_reports_zero_antipatterns(self):
        events = [
            TraceEvent("flash_attn_fwd", "compute", "compute", 0.0, 300.0),
            TraceEvent("gemm_mlp_bwd", "compute", "compute", 300.0, 300.0),
            TraceEvent("ncclKernel_ReduceScatter", "nccl", "nccl", 50.0, 220.0),
            TraceEvent("ncclKernel_AllGather", "nccl", "nccl", 320.0, 220.0),
        ]
        kernels = [
            KernelMetrics(
                name="flash_attn_fwd",
                dur_us=300.0,
                compute_sol_pct=82.0,
                memory_sol_pct=45.0,
                global_load_eff_pct=96.0,
                warp_stall_top="Stall Math Pipe Throttle",
            )
        ]
        res = diagnose_trace_antipatterns(events, kernels)
        self.assertEqual(res["findings"], [])
        self.assertAlmostEqual(res["metrics"]["nccl_exposed_ratio"], 0.0, places=5)


if __name__ == "__main__":
    unittest.main()
