import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

ServingHardware = mod.ServingHardware
estimate_step_latency_ms = mod.estimate_step_latency_ms
simulate_interference = mod.simulate_interference
compute_goodput = mod.compute_goodput


class TestChunkedAndPDServing(unittest.TestCase):
    def test_step_latency_piggybacking_free_decode_bandwidth(self):
        hw = ServingHardware()
        # 512-token prefill alone vs 512-token prefill + 8 decode tokens: weight read is amortized!
        t_pre_only = estimate_step_latency_ms(hw, n_dec=0, n_prefill_chunk=512, kv_prefix_len=0)
        t_dec_only = estimate_step_latency_ms(hw, n_dec=8, n_prefill_chunk=0)
        t_piggy = estimate_step_latency_ms(hw, n_dec=8, n_prefill_chunk=512, kv_prefix_len=0)
        self.assertLess(t_piggy, t_pre_only + t_dec_only)

    def test_colocated_vs_chunked_vs_pd_p99_tpot_and_kv_reread(self):
        hw = ServingHardware()
        colo = simulate_interference(hw, mode="colocated", prompt_len=16384, n_dec=8, decode_steps=60)
        chunk = simulate_interference(hw, mode="chunked", prompt_len=16384, n_dec=8, decode_steps=60, chunk_size=1024)
        pd_stream = simulate_interference(hw, mode="pd_disagg", prompt_len=16384, n_dec=8, decode_steps=60, layerwise_stream=True)
        pd_block = simulate_interference(hw, mode="pd_disagg", prompt_len=16384, n_dec=8, decode_steps=60, layerwise_stream=False)

        # Ordering of P99 TPOT: PD Disagg < Chunked << Colocated
        self.assertLess(pd_stream["tpot_p99_ms"], chunk["tpot_p99_ms"])
        self.assertLess(chunk["tpot_p99_ms"], colo["tpot_p99_ms"] * 0.25)

        # Layerwise RDMA streaming reduces PD TTFT vs blocking transfer
        self.assertLess(pd_stream["ttft_ms"], pd_block["ttft_ms"])

        # Chunked prefill with K=16 chunks has KV re-read factor (K+1)/2 = 8.5x
        self.assertAlmostEqual(chunk["kv_reread_factor"], 8.5, places=4)
        self.assertAlmostEqual(colo["kv_reread_factor"], 1.0, places=4)

    def test_goodput_calculation(self):
        # 5 requests: 3 pass both SLOs, 1 fails TTFT, 1 fails TPOT
        metrics = [(400.0, 25.0), (800.0, 45.0), (1500.0, 20.0), (300.0, 90.0), (950.0, 49.0)]
        gp = compute_goodput(metrics, slo_ttft_ms=1000.0, slo_tpot_ms=50.0, wall_s=2.0)
        self.assertEqual(gp["good_requests"], 3)
        self.assertAlmostEqual(gp["goodput_ratio"], 0.6, places=6)
        self.assertAlmostEqual(gp["goodput_req_s"], 1.5, places=6)


if __name__ == "__main__":
    unittest.main()
