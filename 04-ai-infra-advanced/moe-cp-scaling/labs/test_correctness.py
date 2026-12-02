import importlib
import os
import sys
import unittest
from pathlib import Path
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

simulate_ring_attention_cp = mod.simulate_ring_attention_cp
aux_free_router_balance = mod.aux_free_router_balance
moe_decode_expert_batch_model = mod.moe_decode_expert_batch_model


class TestMoEAndCPScaling(unittest.TestCase):
    def test_zigzag_vs_contiguous_ring_attention_exact_sdpa_and_balance(self):
        torch.manual_seed(0)
        q, k, v = [torch.randn(1, 4, 256, 32) for _ in range(3)]
        ref = F.scaled_dot_product_attention(q, k, v, is_causal=True)

        out_c, work_c, skew_c = simulate_ring_attention_cp(q, k, v, cp_size=4, zigzag=False)
        out_z, work_z, skew_z = simulate_ring_attention_cp(q, k, v, cp_size=4, zigzag=True)

        self.assertTrue(torch.allclose(out_c, ref, atol=1e-5, rtol=1e-4))
        self.assertTrue(torch.allclose(out_z, ref, atol=1e-5, rtol=1e-4))
        self.assertGreater(skew_c, 6.5)  # ~7x causal imbalance on cp_size=4
        self.assertAlmostEqual(skew_z, 1.0, places=5)
        self.assertEqual(len(set(work_z)), 1)

    def test_deepseek_v3_aux_free_router_reduces_hotspot_skew(self):
        torch.manual_seed(42)
        pop_bias = torch.linspace(-1.5, 1.5, 32)
        logits_steps = [torch.randn(2048, 32) * 0.5 + pop_bias for _ in range(180)]

        no_bal = aux_free_router_balance(logits_steps, top_k=4, gamma=0.005, use_aux_free=False)
        bal = aux_free_router_balance(logits_steps, top_k=4, gamma=0.005, use_aux_free=True)

        self.assertGreater(no_bal["final_max_to_avg"], 3.0)
        self.assertLess(bal["final_max_to_avg"], 1.30)
        self.assertLess(bal["final_max_to_avg"], bal["initial_max_to_avg"] * 0.35)

    def test_moe_decode_expert_batch_and_coupon_collector_bandwidth(self):
        # DeepSeek-V3-like: E=256, K=8, B_global=128 -> B_expert = 4.0
        rep = moe_decode_expert_batch_model(
            b_global=128,
            num_experts=256,
            top_k=8,
            expert_weight_bytes=40_000_000,
            hbm_bw_bytes_s=3.35e12,
        )
        self.assertAlmostEqual(rep["b_expert_expected"], 4.0, places=6)
        expected_p = 1.0 - (1.0 - 8 / 256) ** 128
        self.assertAlmostEqual(rep["prob_expert_active"], expected_p, places=6)
        self.assertAlmostEqual(rep["expected_active_experts"], 256 * expected_p, places=4)
        self.assertGreater(rep["expected_active_experts"], 250.0)  # Nearly all 256 experts touched!


if __name__ == "__main__":
    unittest.main()
