import importlib
import os
import sys
import unittest
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

flash_attention_tiled_forward = mod.flash_attention_tiled_forward
standard_attention = mod.standard_attention


class TestFlashAttentionTiled(unittest.TestCase):
    def test_causal_and_non_causal_exact_equivalence(self):
        torch.manual_seed(42)
        for causal in (True, False):
            # Intentionally test non-multiple sequence length (97) to verify boundary handling
            n, d = 97, 32
            q = torch.randn(n, d)
            k = torch.randn(n, d)
            v = torch.randn(n, d)

            ref = standard_attention(q, k, v, causal=causal)
            out, lse, max_tile = flash_attention_tiled_forward(q, k, v, block_m=16, block_n=24, causal=causal)

            self.assertTrue(torch.allclose(ref, out, atol=1e-5, rtol=1e-4))
            self.assertEqual(lse.shape, (n,))
            # Crucial IO-aware invariant: tile buffer never exceeds block_m * block_n (<< N^2)
            self.assertLessEqual(max_tile, 16 * 24)
            self.assertLess(max_tile, n * n // 10)

    def test_lse_matches_exact_logsumexp_for_backward_recompute(self):
        torch.manual_seed(123)
        n, d = 40, 16
        q = torch.randn(n, d) * 2.5
        k = torch.randn(n, d) * 2.5
        v = torch.randn(n, d)

        _, lse, _ = flash_attention_tiled_forward(q, k, v, block_m=12, block_n=10, causal=True)
        scores = (q @ k.T) / (d ** 0.5)
        mask = torch.triu(torch.ones(n, n, dtype=torch.bool), diagonal=1)
        scores = scores.masked_fill(mask, float("-inf"))
        expected_lse = torch.logsumexp(scores, dim=-1)
        self.assertTrue(torch.allclose(lse, expected_lse, atol=1e-5, rtol=1e-4))


if __name__ == "__main__":
    unittest.main()
