import unittest
import torch

from starter import flash_attention_tiled_forward, standard_attention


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


if __name__ == "__main__":
    unittest.main()
