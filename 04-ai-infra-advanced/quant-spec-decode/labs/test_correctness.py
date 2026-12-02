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

quantize_per_group_int4 = mod.quantize_per_group_int4
dequantize_per_group_int4 = mod.dequantize_per_group_int4
awq_salient_channel_scale = mod.awq_salient_channel_scale
speculative_modified_rejection_sample = mod.speculative_modified_rejection_sample
speculative_expected_speedup = mod.speculative_expected_speedup


class TestQuantAndSpecDecode(unittest.TestCase):
    def test_per_group_symmetric_and_asymmetric_int4_quantization(self):
        torch.manual_seed(0)
        # Positive-shifted weight highlights asymmetric quantization advantage
        w = torch.randn(16, 128) * 0.5 + 2.0
        q_sym, s_sym, z_sym = quantize_per_group_int4(w, group_size=32, symmetric=True)
        q_asym, s_asym, z_asym = quantize_per_group_int4(w, group_size=32, symmetric=False)

        self.assertGreaterEqual(int(q_sym.min().item()), -7)
        self.assertLessEqual(int(q_sym.max().item()), 7)
        self.assertEqual(float(z_sym.abs().max().item()), 0.0)
        self.assertGreaterEqual(int(q_asym.min().item()), 0)
        self.assertLessEqual(int(q_asym.max().item()), 15)

        w_hat_sym = dequantize_per_group_int4(q_sym, s_sym, z_sym)
        w_hat_asym = dequantize_per_group_int4(q_asym, s_asym, z_asym)
        mse_sym = (w - w_hat_sym).pow(2).mean().item()
        mse_asym = (w - w_hat_asym).pow(2).mean().item()
        self.assertLess(mse_asym, mse_sym)
        self.assertLess(mse_asym, 0.02)

    def test_awq_channel_scaling_exact_equivalence_and_outlier_protection(self):
        torch.manual_seed(1)
        x = torch.randn(16, 64) * 0.3
        x[:, 0] *= 100.0  # Salient channel
        w = torch.randn(64, 32) * 0.2
        y_ref = x @ w

        x_s, w_s, s = awq_salient_channel_scale(x, w, alpha=0.5)
        # Exact mathematical invariance before quantization: (X/s)(s*W) == X@W
        self.assertTrue(torch.allclose(x_s @ w_s, y_ref, atol=1e-4, rtol=1e-4))
        self.assertGreater(s[0].item(), s[1:].mean().item() * 5.0)

        # Quantizing scaled weights dramatically lowers output MSE under outlier channel
        q0, s0, z0 = quantize_per_group_int4(w.T, group_size=64, symmetric=True)
        mse_plain = ((x @ dequantize_per_group_int4(q0, s0, z0).T) - y_ref).pow(2).mean().item()

        q1, s1, z1 = quantize_per_group_int4(w_s.T, group_size=64, symmetric=True)
        mse_awq = ((x_s @ dequantize_per_group_int4(q1, s1, z1).T) - y_ref).pow(2).mean().item()
        self.assertLess(mse_awq, mse_plain * 0.25)

    def test_speculative_decoding_lossless_and_speedup_formula(self):
        torch.manual_seed(7)
        logits_p = torch.randn(24) * 1.5
        logits_q = logits_p + torch.randn(24) * 0.6
        p = F.softmax(logits_p, dim=-1)
        q = F.softmax(logits_q, dim=-1)

        res = speculative_modified_rejection_sample(p, q, n_samples=150_000, seed=123)
        self.assertLess(res["tvd"], 0.01)
        self.assertAlmostEqual(res["empirical_accept_rate"], res["theory_accept_rate"], delta=0.01)

        # Typical textbook check: alpha=0.8, gamma=5, c=0.05 => E[tokens] ~= 3.689, speedup ~= 2.95x
        sp = speculative_expected_speedup(alpha=0.8, gamma=5, draft_cost_ratio=0.05)
        self.assertAlmostEqual(sp["expected_tokens"], (1.0 - 0.8**6) / 0.2, places=6)
        self.assertAlmostEqual(sp["speedup"], sp["expected_tokens"] / 1.25, places=6)


if __name__ == "__main__":
    unittest.main()
