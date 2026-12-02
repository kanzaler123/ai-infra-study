import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

RequestTrace = mod.RequestTrace
percentile = mod.percentile
analyze_serving_traces = mod.analyze_serving_traces
model_cuda_graph_step = mod.model_cuda_graph_step


class TestServingTelemetryAndCudaGraph(unittest.TestCase):
    def test_percentile_linear_interpolation(self):
        vals = [10.0, 20.0, 30.0, 40.0, 50.0]
        self.assertAlmostEqual(percentile(vals, 50), 30.0, places=6)
        self.assertAlmostEqual(percentile(vals, 25), 20.0, places=6)
        self.assertAlmostEqual(percentile(vals, 95), 48.0, places=6)

    def test_analyze_serving_traces_ttft_tpot_itl_and_goodput(self):
        # 4 requests over wall window [0.0, 1.5]:
        # r1: TTFT=100ms, 5 tokens spaced 20ms -> TPOT=20ms (PASS)
        # r2: TTFT=200ms, 5 tokens spaced 30ms -> TPOT=30ms (PASS)
        # r3: TTFT=1200ms (>1000ms SLO!), 5 tokens spaced 20ms -> FAIL TTFT
        # r4: TTFT=150ms, 5 tokens spaced 80ms (>50ms SLO!) -> FAIL TPOT
        traces = [
            RequestTrace("r1", 0.0, [0.10, 0.12, 0.14, 0.16, 0.18]),
            RequestTrace("r2", 0.1, [0.30, 0.33, 0.36, 0.39, 0.42]),
            RequestTrace("r3", 0.2, [1.40, 1.42, 1.44, 1.46, 1.48]),
            RequestTrace("r4", 0.3, [0.45, 0.53, 0.61, 0.69, 0.77]),
        ]
        rep = analyze_serving_traces(traces, slo_ttft_ms=1000.0, slo_tpot_ms=50.0)
        self.assertEqual(rep["num_requests"], 4)
        self.assertAlmostEqual(rep["wall_s"], 1.48, places=6)
        self.assertAlmostEqual(rep["output_throughput_tok_s"], 20 / 1.48, places=4)
        self.assertAlmostEqual(rep["goodput_ratio"], 0.5, places=6)
        self.assertAlmostEqual(rep["goodput_tok_s"], 10 / 1.48, places=4)
        self.assertAlmostEqual(rep["ttft_ms"]["p50"], 175.0, places=4)
        self.assertAlmostEqual(rep["tpot_ms"]["p50"], 25.0, places=4)
        self.assertAlmostEqual(rep["itl_ms"]["p99"], 80.0, places=4)

    def test_cuda_graph_amortization_and_bucket_padding(self):
        # Low-batch memory-bound decode (gpu_step=5ms, cpu_launch=5ms) -> large speedup
        low = model_cuda_graph_step(batch_size=13, gpu_step_ms=5.0, num_kernels=250, launch_overhead_us=20.0)
        self.assertEqual(low["selected_bucket"], 16)
        self.assertAlmostEqual(low["padding_ratio"], 3 / 16, places=6)
        self.assertGreater(low["speedup"], 1.2)

        # High-batch / long prefill (gpu_step=80ms >> cpu_launch=5ms) -> diminishing speedup
        high = model_cuda_graph_step(batch_size=64, gpu_step_ms=80.0, num_kernels=250, launch_overhead_us=20.0)
        self.assertEqual(high["selected_bucket"], 64)
        self.assertAlmostEqual(high["padding_ratio"], 0.0, places=6)
        self.assertLess(high["speedup"], 1.05)

        # Exceeds max capture bucket -> falls back to eager (speedup == 1.0)
        fallback = model_cuda_graph_step(batch_size=256, gpu_step_ms=50.0, capture_buckets=(1, 4, 16, 64))
        self.assertIsNone(fallback["selected_bucket"])
        self.assertAlmostEqual(fallback["speedup"], 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
