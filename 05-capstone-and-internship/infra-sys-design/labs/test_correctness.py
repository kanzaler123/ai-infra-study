import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
ModelSpec = TARGET.ModelSpec
GpuSpec = TARGET.GpuSpec
kv_bytes_per_token = TARGET.kv_bytes_per_token
max_kv_concurrency = TARGET.max_kv_concurrency
roofline_critical_batch = TARGET.roofline_critical_batch
littles_law_concurrency = TARGET.littles_law_concurrency
zero_and_tp_comm_analysis = TARGET.zero_and_tp_comm_analysis
estimate_cluster_and_cost = TARGET.estimate_cluster_and_cost


class TestInfraSysDesignCalculators(unittest.TestCase):
    QWEN_7B = ModelSpec("Qwen2.5-7B", params_b=7.6, layers=28, n_kv_heads=4, head_dim=128)
    LLAMA_70B = ModelSpec("Llama-3-70B", params_b=70.6, layers=80, n_kv_heads=8, head_dim=128)
    RTX_4090 = GpuSpec("RTX 4090", hbm_gb=24.0, hbm_bw_tbps=1.01, peak_tflops=165.0, usd_per_hour=0.60)
    H100_SXM = GpuSpec("H100 SXM", hbm_gb=80.0, hbm_bw_tbps=3.35, peak_tflops=989.0, usd_per_hour=3.00)

    def test_kv_bytes_per_token_and_max_concurrency(self):
        # Qwen2.5-7B FP16: 2 * 28 * 4 * 128 * 2 = 57,344 bytes = 56 KB/tok
        self.assertEqual(kv_bytes_per_token(self.QWEN_7B, kv_dtype_bytes=2), 57_344)
        # Llama-3-70B FP16: 2 * 80 * 8 * 128 * 2 = 327,680 bytes = 320 KB/tok
        self.assertEqual(kv_bytes_per_token(self.LLAMA_70B, kv_dtype_bytes=2), 327_680)

        # 4x H100 TP=4 BF16 Llama-3-70B @ 16K context -> ~26 concurrent sequences
        conc_70b = max_kv_concurrency(self.LLAMA_70B, self.H100_SXM, seq_len=16384, tp=4)
        self.assertEqual(conc_70b, 26)
        # 1x RTX 4090 BF16 Qwen2.5-7B @ 8K context -> usable 5.2 GB / 0.4375 GiB = 11 concurrent sequences
        conc_7b = max_kv_concurrency(self.QWEN_7B, self.RTX_4090, seq_len=8192, tp=1)
        self.assertEqual(conc_7b, 11)

    def test_roofline_ridge_and_critical_batch(self):
        ridge_h100, b_bf16 = roofline_critical_batch(self.H100_SXM, weight_bytes=2.0)
        self.assertAlmostEqual(ridge_h100, 989.0 / 3.35, places=4)
        self.assertAlmostEqual(b_bf16, ridge_h100, places=4)

        _, b_fp8 = roofline_critical_batch(self.H100_SXM, weight_bytes=1.0)
        self.assertAlmostEqual(b_fp8, ridge_h100 / 2.0, places=4)

    def test_littles_law_concurrency(self):
        self.assertAlmostEqual(littles_law_concurrency(12.5, 4.0), 50.0, places=6)
        with self.assertRaises(ValueError):
            littles_law_concurrency(-1.0, 2.0)

    def test_zero_and_tp_communication_ratios(self):
        z2 = zero_and_tp_comm_analysis(70.0, dp=8, tp=8, hidden_dim=8192, seq_len=4096, batch_size=1, zero_stage=2)
        z3 = zero_and_tp_comm_analysis(70.0, dp=8, tp=8, hidden_dim=8192, seq_len=4096, batch_size=1, zero_stage=3)
        # ZeRO-3 transfers 3*Psi vs ZeRO-2's 2*Psi -> exact 1.5x ratio
        self.assertAlmostEqual(z3["zero_comm_gb"] / z2["zero_comm_gb"], 1.5, places=6)
        self.assertAlmostEqual(z2["zero_comm_gb"], 2.0 * (7 / 8) * 140.0, places=5)

        tp1 = zero_and_tp_comm_analysis(70.0, dp=8, tp=1, hidden_dim=8192, seq_len=4096, batch_size=1, zero_stage=2)
        self.assertEqual(tp1["tp_allreduce_per_layer_mb"], 0.0)
        self.assertGreater(z2["tp_comm_bytes_per_flop"], 0.0)
        # TP=8 activation per layer: 4096*8192*2 = 64 MiB -> 4*(7/8)*64 = 224 MiB
        self.assertAlmostEqual(z2["tp_allreduce_per_layer_mb"], 224.0, places=5)

    def test_cluster_gpu_count_and_cost_per_million_tokens(self):
        res = estimate_cluster_and_cost(
            params_b=70.0,
            train_tokens_t=15.0,
            target_days=30.0,
            gpu=self.H100_SXM,
            mfu=0.45,
            serving_goodput_tok_s=500.0,
        )
        # Total FLOPs = 6 * 70e9 * 15e12 = 6.3e24; 30d * 86400 * 989e12 * 0.45 = 1.1535696e21 -> ceil = 5462 GPUs
        self.assertEqual(res["required_train_gpus"], 5462.0)
        self.assertAlmostEqual(res["train_cost_usd"], 5462.0 * 30.0 * 24.0 * 3.00, places=2)
        # $3.00/hr / (3600 * 500 tok/s) * 1e6 = $1.6667 / 1M tokens
        self.assertAlmostEqual(res["usd_per_1m_output_tokens"], (3.00 / 1_800_000.0) * 1e6, places=6)


if __name__ == "__main__":
    unittest.main()
