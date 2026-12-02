import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
merge_intervals = mod.merge_intervals
detect_sync_stalls = mod.detect_sync_stalls
analyze_trace_timeline = mod.analyze_trace_timeline
detect_graph_break_hotspots = mod.detect_graph_break_hotspots
estimate_fusion_speedup = mod.estimate_fusion_speedup


class TestPyTorchProfiler(unittest.TestCase):
    def test_merge_intervals_handles_multistream_overlap(self):
        merged = merge_intervals([(10.0, 30.0), (20.0, 50.0), (60.0, 70.0), (50.0, 55.0), (5.0, 5.0)])
        self.assertEqual(merged, [(10.0, 55.0), (60.0, 70.0)])

    def test_timeline_detects_cpu_launch_bound_bubbles(self):
        # 4 tiny 10us GPU kernels separated by 40us CPU dispatch gaps -> heavy launch-bound bubbles!
        events = [
            {"name": "aten::add", "cat": "cpu_op", "ph": "X", "ts": 0, "dur": 45},
            {"name": "elementwise_k1", "cat": "kernel", "ph": "X", "ts": 10, "dur": 10},
            {"name": "aten::silu", "cat": "cpu_op", "ph": "X", "ts": 50, "dur": 45},
            {"name": "elementwise_k2", "cat": "kernel", "ph": "X", "ts": 60, "dur": 10},
            {"name": "aten::mul", "cat": "cpu_op", "ph": "X", "ts": 100, "dur": 45},
            {"name": "elementwise_k3", "cat": "kernel", "ph": "X", "ts": 110, "dur": 10},
            {"name": "aten::rsqrt", "cat": "cpu_op", "ph": "X", "ts": 150, "dur": 50},
            {"name": "elementwise_k4", "cat": "kernel", "ph": "X", "ts": 190, "dur": 10},
        ]
        summary = analyze_trace_timeline(events)
        self.assertEqual(summary["total_span_us"], 200.0)
        self.assertEqual(summary["gpu_active_us"], 40.0)
        self.assertAlmostEqual(summary["gpu_utilization"], 0.20, places=4)
        self.assertAlmostEqual(summary["bubble_ratio"], 0.80, places=4)
        self.assertEqual(summary["kernel_count"], 4)
        self.assertEqual(summary["bottleneck_class"], "cpu_launch_bound")

    def test_multistream_overlap_never_exceeds_100_percent_and_detects_sync_stalls(self):
        # Two overlapping CUDA streams running GEMM + AllReduce concurrently, followed by an aten::item sync stall
        events = [
            {"name": "gemm_stream0", "cat": "kernel", "ph": "X", "ts": 0, "dur": 100},
            {"name": "nccl_stream1", "cat": "kernel", "ph": "X", "ts": 20, "dur": 100},
            {"name": "aten::item", "cat": "cpu_op", "ph": "X", "ts": 120, "dur": 250},
            {"name": "cudaStreamSynchronize", "cat": "cuda_runtime", "ph": "X", "ts": 125, "dur": 240},
            {"name": "cudaMemcpyAsync", "cat": "cuda_runtime", "ph": "X", "ts": 380, "dur": 120},  # async -> NOT a sync stall!
            {"name": "post_kernel", "cat": "kernel", "ph": "X", "ts": 370, "dur": 130},
        ]
        stalls = detect_sync_stalls(events, min_stall_us=100.0)
        self.assertEqual(len(stalls), 2)
        self.assertEqual(stalls[0]["name"], "aten::item")
        self.assertEqual(stalls[0]["cause"], "d2h_scalar_item_sync")
        self.assertEqual(stalls[1]["cause"], "explicit_cuda_synchronize")

        summary = analyze_trace_timeline(events, min_stall_us=100.0)
        # Merged GPU active = [0, 120] (120) + [370, 500] (130) = 250us out of 500us (raw sum was 330us!)
        self.assertEqual(summary["gpu_active_us"], 250.0)
        self.assertEqual(summary["raw_gpu_sum_us"], 330.0)
        self.assertLessEqual(summary["gpu_utilization"], 1.0)
        self.assertEqual(summary["bottleneck_class"], "sync_stalled")

    def test_graph_break_hotspots_and_recompiles(self):
        breaks = [
            {"location": "model.py:42", "reason": "data-dependent control flow (if x.sum() > 0)", "recompiles": 2},
            {"location": "model.py:42", "reason": "data-dependent control flow (if x.sum() > 0)", "recompiles": 1},
            {"location": "model.py:88", "reason": "call to print()", "recompiles": 0},
        ]
        report = detect_graph_break_hotspots(breaks, total_ops=12)
        self.assertEqual(report["break_count"], 3)
        self.assertEqual(report["subgraph_count"], 4)
        self.assertEqual(report["total_recompiles"], 3)
        self.assertAlmostEqual(report["fusion_efficiency"], 9 / 12, places=4)
        self.assertEqual(report["hotspots"][0]["location"], "model.py:42")
        self.assertEqual(report["hotspots"][0]["count"], 2)

    def test_fusion_speedup_hbm_traffic_model(self):
        # 5 consecutive ops on 512 MB tensor @ 1000 GB/s HBM: ~5x traffic reduction & ~4.9x speedup
        res = estimate_fusion_speedup(num_ops=5, tensor_bytes=512_000_000, hbm_bw_gbps=1000.0, launch_us=15.0)
        self.assertEqual(res["traffic_reduction"], 5)
        self.assertEqual(res["eager_traffic_bytes"], 5 * res["fused_traffic_bytes"])
        self.assertGreater(res["speedup"], 4.5)
        self.assertLessEqual(res["speedup"], 5.01)


if __name__ == "__main__":
    unittest.main()
