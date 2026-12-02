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

cute_layout_offset = mod.cute_layout_offset
cute_swizzle = mod.cute_swizzle
count_bank_conflicts = mod.count_bank_conflicts
quantize_mxfp4 = mod.quantize_mxfp4
dequantize_mxfp4 = mod.dequantize_mxfp4
quantize_nvfp4 = mod.quantize_nvfp4
dequantize_nvfp4 = mod.dequantize_nvfp4
fused_linear_cross_entropy_chunked = mod.fused_linear_cross_entropy_chunked


class TestBlackwellCuteFP4(unittest.TestCase):
    def test_cute_layout_mapping_and_bounds_validation(self):
        # Row-major 4x8: stride=(8, 1); Col-major 4x8: stride=(1, 4)
        self.assertEqual(cute_layout_offset((2, 5), (4, 8), (8, 1)), 21)
        self.assertEqual(cute_layout_offset((2, 5), (4, 8), (1, 4)), 22)
        # Nested 2x2 tiled layout flattened as 4D: (tile_r, in_r, tile_c, in_c)
        self.assertEqual(cute_layout_offset((1, 2, 1, 3), (2, 4, 2, 4), (32, 4, 16, 1)), 59)
        with self.assertRaises(ValueError):
            cute_layout_offset((4, 0), (4, 8), (8, 1))

    def test_cute_swizzle_involution_and_zero_bank_conflict(self):
        # 8x32 FP32 matrix (row stride = 128 bytes = 32 banks * 4 bytes/bank)
        # Swizzle<3, 4, 3> XORs bits [7..9] (row mod 8) into bits [4..6] (16-byte chunk in row)
        raw_col0 = [r * 128 + 0 for r in range(8)]
        swz_col0 = [cute_swizzle(off, 3, 4, 3) for off in raw_col0]

        # Must be strictly self-inverse (involutive)
        for off, swz in zip(raw_col0, swz_col0):
            self.assertEqual(cute_swizzle(swz, 3, 4, 3), off)

        # Raw column access hits 8-way bank conflict; swizzled access is strictly conflict-free (1-way)!
        self.assertEqual(count_bank_conflicts(raw_col0, num_banks=32, bank_width_bytes=4), 8)
        self.assertEqual(count_bank_conflicts(swz_col0, num_banks=32, bank_width_bytes=4), 1)

        # Same-word broadcast must be 1-way (no conflict)
        self.assertEqual(count_bank_conflicts([16] * 32, num_banks=32, bank_width_bytes=4), 1)

        with self.assertRaises(ValueError):
            cute_swizzle(128, b_bits=4, m_base=2, s_shift=2)  # S < B illegal

    def test_mxfp4_and_nvfp4_microscaling_accuracy_and_bpw(self):
        torch.manual_seed(42)
        w = torch.randn(8, 256) * 0.5
        w[:, ::32] *= 4.0  # Inject sparse local outliers
        w[7, :] = 0.0      # Zero-row safety check

        mx_pack = quantize_mxfp4(w, block_size=32)
        nv_pack = quantize_nvfp4(w, block_size=16)

        self.assertAlmostEqual(mx_pack["bpw"], 4.25, places=6)
        self.assertAlmostEqual(nv_pack["bpw"], 4.50, places=6)
        self.assertLessEqual(int(mx_pack["codes"].max().item()), 15)
        self.assertLessEqual(int(nv_pack["codes"].max().item()), 15)

        # Verify MXFP4 positive scales are exact powers of 2
        pos_mx = mx_pack["scales"][mx_pack["scales"] > 0]
        log2_mx = torch.log2(pos_mx)
        self.assertTrue(torch.allclose(log2_mx, torch.round(log2_mx), atol=1e-5))

        w_mx = dequantize_mxfp4(mx_pack)
        w_nv = dequantize_nvfp4(nv_pack)
        self.assertFalse(torch.isnan(w_mx).any().item())
        self.assertFalse(torch.isnan(w_nv).any().item())
        self.assertEqual(float(w_mx[7].abs().max().item()), 0.0)
        self.assertEqual(float(w_nv[7].abs().max().item()), 0.0)

        mse_mx = (w[:7] - w_mx[:7]).pow(2).mean().item()
        mse_nv = (w[:7] - w_nv[:7]).pow(2).mean().item()
        # NVFP4 (16-elem + E4M3 mantissa) decisively outperforms MXFP4 (32-elem + power-of-2 E8M0)
        self.assertLess(mse_nv, mse_mx * 0.65)
        self.assertLess(mse_nv, 0.025)

    def test_fused_linear_cross_entropy_exact_gradients_and_memory_savings(self):
        torch.manual_seed(7)
        N, D, V = 130, 32, 257  # Non-divisible chunk boundary test
        h = torch.randn(N, D, requires_grad=True)
        w = torch.randn(V, D, requires_grad=True)
        targets = torch.randint(0, V, (N,))
        targets[::11] = -100  # Ignored padding targets

        # Naive PyTorch reference (materializes full [N, V] logits)
        loss_ref = F.cross_entropy(h @ w.T, targets, ignore_index=-100)
        loss_ref.backward()

        # Chunked Fused Linear Cross-Entropy (chunk_size=16 => >8x peak logits reduction)
        res = fused_linear_cross_entropy_chunked(h, w, targets, chunk_size=16, ignore_index=-100)
        self.assertAlmostEqual(res["loss"], loss_ref.item(), places=5)
        self.assertTrue(torch.allclose(res["grad_hidden"], h.grad, atol=1e-5, rtol=1e-4))
        self.assertTrue(torch.allclose(res["grad_weight"], w.grad, atol=1e-5, rtol=1e-4))
        self.assertEqual(res["peak_logits_elements"], 16 * V)
        self.assertEqual(res["naive_logits_elements"], N * V)
        self.assertGreater(res["memory_reduction_ratio"], 8.0)


if __name__ == "__main__":
    unittest.main()
