"""Unit tests for Stage 0B Node 1: linalg-prob-intuition."""

from __future__ import annotations

import importlib
import math
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
target = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestLinalgProbIntuition(unittest.TestCase):
    def test_matmul_values_and_shape_validation(self) -> None:
        a = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]  # 2x3
        b = [[7.0, 8.0], [9.0, 10.0], [11.0, 12.0]]  # 3x2
        c = target.matmul(a, b)
        self.assertEqual(len(c), 2)
        self.assertEqual(len(c[0]), 2)
        self.assertAlmostEqual(c[0][0], 58.0, places=6)
        self.assertAlmostEqual(c[0][1], 64.0, places=6)
        self.assertAlmostEqual(c[1][0], 139.0, places=6)
        self.assertAlmostEqual(c[1][1], 154.0, places=6)

        with self.assertRaises(ValueError):
            target.matmul([[1.0, 2.0]], [[1.0, 2.0]])  # (1,2) @ (1,2) invalid

    def test_stable_softmax_extreme_logits_and_shift_invariance(self) -> None:
        base = [1.0, 2.0, 0.0]
        shifted_pos = [z + 1000.0 for z in base]
        shifted_neg = [z - 1000.0 for z in base]

        p_base = target.stable_softmax(base)
        p_pos = target.stable_softmax(shifted_pos)
        p_neg = target.stable_softmax(shifted_neg)

        self.assertAlmostEqual(sum(p_pos), 1.0, places=9)
        self.assertAlmostEqual(sum(p_neg), 1.0, places=9)
        for pb, pp, pn in zip(p_base, p_pos, p_neg):
            self.assertTrue(math.isfinite(pp) and math.isfinite(pn))
            self.assertAlmostEqual(pb, pp, places=9)
            self.assertAlmostEqual(pb, pn, places=9)

    def test_log_softmax_avoids_underflow(self) -> None:
        logits = [-1000.0, 0.0]
        lprobs = target.log_softmax(logits)
        self.assertTrue(all(math.isfinite(x) for x in lprobs))
        self.assertAlmostEqual(lprobs[0], -1000.0, places=6)
        self.assertAlmostEqual(lprobs[1], 0.0, places=6)

        moderate = [1.5, -0.5, 2.2]
        probs = target.stable_softmax(moderate)
        lprobs_mod = target.log_softmax(moderate)
        for p, lp in zip(probs, lprobs_mod):
            self.assertAlmostEqual(lp, math.log(p), places=9)

    def test_cross_entropy_and_perplexity_baselines(self) -> None:
        vocab_size = 10
        uniform = [[0.0] * vocab_size, [3.0] * vocab_size]
        loss_uniform = target.cross_entropy_loss(uniform, [0, 7])
        self.assertAlmostEqual(loss_uniform, math.log(vocab_size), places=9)
        self.assertAlmostEqual(target.perplexity(loss_uniform), float(vocab_size), places=7)

        confident = [[20.0, 0.0, 0.0], [0.0, 20.0, 0.0]]
        loss_conf = target.cross_entropy_loss(confident, [0, 1])
        self.assertLess(loss_conf, 1e-6)
        self.assertAlmostEqual(target.perplexity(loss_conf), 1.0, places=5)

    def test_cross_entropy_analytic_gradient_matches_finite_diff(self) -> None:
        logits = [1.2, -0.7, 2.5, 0.3]
        y = 2
        probs = target.stable_softmax(logits)
        eps = 1e-6
        for j in range(len(logits)):
            z_plus = logits[:j] + [logits[j] + eps] + logits[j + 1 :]
            z_minus = logits[:j] + [logits[j] - eps] + logits[j + 1 :]
            l_plus = target.cross_entropy_loss([z_plus], [y])
            l_minus = target.cross_entropy_loss([z_minus], [y])
            num_grad = (l_plus - l_minus) / (2.0 * eps)
            expected = probs[j] - (1.0 if j == y else 0.0)
            self.assertAlmostEqual(num_grad, expected, places=5)


if __name__ == "__main__":
    unittest.main()
