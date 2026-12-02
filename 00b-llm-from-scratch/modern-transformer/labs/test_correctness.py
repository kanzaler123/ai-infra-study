"""Unit tests for Stage 0B Node 5: modern-transformer."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
target = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestModernTransformer(unittest.TestCase):
    def test_rmsnorm_unit_rms_and_positive_scale_invariance(self) -> None:
        torch.manual_seed(1)
        norm = target.RMSNorm(d_model=32, eps=1e-6)
        x = torch.randn(2, 7, 32)
        y = norm(x)
        self.assertEqual(y.shape, x.shape)
        rms = y.pow(2).mean(dim=-1).sqrt()
        self.assertTrue(torch.allclose(rms, torch.ones_like(rms), atol=1e-4))

        y_scaled = norm(7.5 * x)
        self.assertTrue(torch.allclose(y, y_scaled, atol=1e-4))

    def test_swiglu_shape_and_three_matrix_gradients(self) -> None:
        torch.manual_seed(2)
        ffn = target.SwiGLUFFN(d_model=32)
        x = torch.randn(2, 5, 32, requires_grad=True)
        y = ffn(x)
        self.assertEqual(y.shape, x.shape)
        y.pow(2).mean().backward()

        self.assertIsNotNone(x.grad)
        for attr in ("w1", "w2", "w3"):
            proj = getattr(ffn, attr)
            self.assertIsNone(proj.bias)
            self.assertIsNotNone(proj.weight.grad)
            self.assertGreater(proj.weight.grad.abs().sum().item(), 0.0)

    def test_gqa_kv_param_reduction_and_group_validation(self) -> None:
        with self.assertRaises(ValueError):
            target.GroupedQueryAttention(d_model=32, n_heads=8, n_kv_heads=3)

        mha = target.GroupedQueryAttention(d_model=64, n_heads=8, n_kv_heads=8)
        gqa = target.GroupedQueryAttention(d_model=64, n_heads=8, n_kv_heads=2)

        mha_kv = mha.k_proj.weight.numel() + mha.v_proj.weight.numel()
        gqa_kv = gqa.k_proj.weight.numel() + gqa.v_proj.weight.numel()
        self.assertEqual(mha_kv, 4 * gqa_kv)

        x = torch.randn(2, 9, 64)
        out = gqa(x)
        self.assertEqual(out.shape, (2, 9, 64))

    def test_modern_transformer_lm_causal_invariance_and_backprop(self) -> None:
        torch.manual_seed(5)
        model = target.ModernTransformerLM(
            vocab_size=64,
            d_model=32,
            n_layers=2,
            n_heads=4,
            n_kv_heads=2,
            max_seq_len=32,
            tie_weights=False,
        )
        model.eval()
        idx1 = torch.randint(0, 64, (2, 10))
        idx2 = idx1.clone()
        idx2[:, -1] = (idx2[:, -1] + 7) % 64  # mutate final future token

        logits1 = model(idx1)
        logits2 = model(idx2)
        self.assertEqual(tuple(logits1.shape), (2, 10, 64))
        # Prefix logits 0..8 must be completely unaffected by mutating token 9
        self.assertTrue(torch.allclose(logits1[:, :-1, :], logits2[:, :-1, :], atol=1e-5))

        loss = logits1.pow(2).mean()
        loss.backward()
        for name, param in model.named_parameters():
            self.assertIsNotNone(param.grad, f"Missing grad for {name}")
            self.assertTrue(torch.isfinite(param.grad).all(), f"Non-finite grad for {name}")

    def test_weight_tying_shares_storage_and_cuts_unique_params(self) -> None:
        tied = target.ModernTransformerLM(
            vocab_size=128, d_model=32, n_layers=1, n_heads=4, n_kv_heads=2, tie_weights=True
        )
        untied = target.ModernTransformerLM(
            vocab_size=128, d_model=32, n_layers=1, n_heads=4, n_kv_heads=2, tie_weights=False
        )
        self.assertEqual(tied.tok_emb.weight.data_ptr(), tied.lm_head.weight.data_ptr())
        tied_params = sum(p.numel() for p in tied.parameters())
        untied_params = sum(p.numel() for p in untied.parameters())
        self.assertEqual(untied_params - tied_params, 128 * 32)


if __name__ == "__main__":
    unittest.main()
