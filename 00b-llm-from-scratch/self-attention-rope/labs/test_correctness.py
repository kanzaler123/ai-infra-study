"""Unit tests for Stage 0B Node 4: self-attention-rope."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
target = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestSelfAttentionRoPE(unittest.TestCase):
    def test_rope_preserves_vector_norm_and_validates_even_dim(self) -> None:
        torch.manual_seed(7)
        with self.assertRaises(ValueError):
            target.precompute_rope_freqs(16, 7)  # odd head_dim must fail

        cos, sin = target.precompute_rope_freqs(16, 12)
        self.assertEqual(tuple(cos.shape), (16, 6))
        self.assertEqual(tuple(sin.shape), (16, 6))

        x = torch.randn(2, 3, 16, 12)
        x_rot = target.apply_rope(x, cos, sin)
        self.assertEqual(x_rot.shape, x.shape)
        self.assertTrue(torch.allclose(x.norm(dim=-1), x_rot.norm(dim=-1), atol=1e-5))

    def test_rope_relative_position_invariance(self) -> None:
        torch.manual_seed(11)
        head_dim = 16
        cos, sin = target.precompute_rope_freqs(64, head_dim)
        q_vec = torch.randn(head_dim)
        k_vec = torch.randn(head_dim)

        # Place identical q_vec at positions m and m+delta, k_vec at n and n+delta
        q_seq = q_vec.view(1, 1, 1, head_dim).expand(1, 1, 64, head_dim).clone()
        k_seq = k_vec.view(1, 1, 1, head_dim).expand(1, 1, 64, head_dim).clone()
        q_rot = target.apply_rope(q_seq, cos, sin)[0, 0]
        k_rot = target.apply_rope(k_seq, cos, sin)[0, 0]

        m, n, delta = 9, 4, 23
        dot_orig = torch.dot(q_rot[m], k_rot[n])
        dot_shifted = torch.dot(q_rot[m + delta], k_rot[n + delta])
        self.assertAlmostEqual(dot_orig.item(), dot_shifted.item(), places=5)

        # Different relative distance must generally differ
        dot_diff_dist = torch.dot(q_rot[m + 2], k_rot[n])
        self.assertNotAlmostEqual(dot_orig.item(), dot_diff_dist.item(), places=3)

    def test_sdpa_matches_pytorch_and_has_zero_upper_triangle(self) -> None:
        torch.manual_seed(13)
        q = torch.randn(2, 4, 10, 16)
        k = torch.randn(2, 4, 10, 16)
        v = torch.randn(2, 4, 10, 16)

        out, attn = target.scaled_dot_product_attention(q, k, v, is_causal=True)
        ref = F.scaled_dot_product_attention(q, k, v, is_causal=True)

        self.assertTrue(torch.allclose(out, ref, atol=1e-5))
        upper = torch.triu(attn, diagonal=1)
        self.assertEqual(upper.abs().max().item(), 0.0)
        self.assertTrue(torch.allclose(attn.sum(dim=-1), torch.ones(2, 4, 10), atol=1e-5))

    def test_causal_self_attention_zero_future_leakage(self) -> None:
        torch.manual_seed(19)
        attn_mod = target.CausalSelfAttention(d_model=32, n_heads=4, max_seq_len=32, use_rope=True)
        attn_mod.eval()

        x1 = torch.randn(2, 12, 32)
        x2 = x1.clone()
        x2[:, 7:, :] += 50.0  # drastically alter future tokens 7..11

        with torch.no_grad():
            y1 = attn_mod(x1)
            y2 = attn_mod(x2)

        self.assertEqual(tuple(y1.shape), (2, 12, 32))
        # Prefix positions 0..6 must be strictly identical!
        self.assertTrue(torch.allclose(y1[:, :7, :], y2[:, :7, :], atol=1e-5))
        # Positions >= 7 must reflect the perturbation
        self.assertGreater((y1[:, 7:, :] - y2[:, 7:, :]).abs().max().item(), 1e-2)

    def test_causal_self_attention_gradients_flow_cleanly(self) -> None:
        torch.manual_seed(23)
        attn_mod = target.CausalSelfAttention(d_model=24, n_heads=3, max_seq_len=32, use_rope=True)
        x = torch.randn(2, 8, 24, requires_grad=True)
        out = attn_mod(x)
        loss = out.pow(2).mean()
        loss.backward()

        self.assertIsNotNone(x.grad)
        self.assertTrue(torch.isfinite(x.grad).all())
        for name, param in attn_mod.named_parameters():
            self.assertIsNotNone(param.grad, f"Missing gradient on {name}")
            self.assertTrue(torch.isfinite(param.grad).all(), f"Non-finite grad on {name}")


if __name__ == "__main__":
    unittest.main()
