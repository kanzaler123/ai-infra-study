"""Unit tests for Stage 0B Node 2: micrograd-autograd."""

from __future__ import annotations

import importlib
import math
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
target = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestMicrogradAutograd(unittest.TestCase):
    def test_shared_node_diamond_accumulation(self) -> None:
        a = target.Value(3.0)
        b = a * a + a + a  # f(a) = a^2 + 2a -> f'(a) = 2a + 2 = 8.0
        b.backward()
        self.assertAlmostEqual(b.data, 15.0, places=7)
        self.assertAlmostEqual(a.grad, 8.0, places=7)

    def test_complex_expression_matches_finite_diff(self) -> None:
        def build_expr(vals: list) -> object:
            x, y, z = vals
            return ((x * y + z.exp()) / (x + 2.5)).tanh() + (y - 1.2).relu() * z

        xs = [1.3, 2.1, -0.4]
        v_xs = [target.Value(v) for v in xs]
        out = build_expr(v_xs)
        out.backward()

        def float_fn(fs: list[float]) -> float:
            x, y, z = fs
            return math.tanh((x * y + math.exp(z)) / (x + 2.5)) + max(0.0, y - 1.2) * z

        num_grads = target.numerical_grad(float_fn, xs, eps=1e-6)
        for v, ng in zip(v_xs, num_grads):
            self.assertAlmostEqual(v.grad, ng, places=5)

    def test_matches_pytorch_autograd_reference(self) -> None:
        try:
            import torch
        except ImportError:
            self.skipTest("PyTorch not installed")

        x1, x2, w1, w2, b = 2.0, 0.0, -3.0, 1.0, 6.881373587
        vx1, vx2 = target.Value(x1), target.Value(x2)
        vw1, vw2, vb = target.Value(w1), target.Value(w2), target.Value(b)
        vn = vx1 * vw1 + vx2 * vw2 + vb
        vo = vn.tanh() + (vw1 / (vw2 + 2.0)) ** 2
        vo.backward()

        tx1 = torch.tensor(x1, dtype=torch.float64, requires_grad=True)
        tx2 = torch.tensor(x2, dtype=torch.float64, requires_grad=True)
        tw1 = torch.tensor(w1, dtype=torch.float64, requires_grad=True)
        tw2 = torch.tensor(w2, dtype=torch.float64, requires_grad=True)
        tb = torch.tensor(b, dtype=torch.float64, requires_grad=True)
        tn = tx1 * tw1 + tx2 * tw2 + tb
        to = tn.tanh() + (tw1 / (tw2 + 2.0)) ** 2
        to.backward()

        self.assertAlmostEqual(vo.data, to.item(), places=6)
        for v, t in [(vx1, tx1), (vx2, tx2), (vw1, tw1), (vw2, tw2), (vb, tb)]:
            self.assertAlmostEqual(v.grad, t.grad.item(), places=6)

    def test_relu_branches_and_reverse_operators(self) -> None:
        a = target.Value(-2.5)
        b = target.Value(4.0)
        y = 10.0 - (a.relu() + 6.0 / b)  # a.relu() = 0 -> da = 0; d/db(-6/b) = 6/b^2 = 0.375
        y.backward()
        self.assertAlmostEqual(y.data, 8.5, places=7)
        self.assertAlmostEqual(a.grad, 0.0, places=7)
        self.assertAlmostEqual(b.grad, 6.0 / 16.0, places=7)

    def test_tiny_mlp_step_converges_and_zeros_grad(self) -> None:
        weights = [target.Value(0.4), target.Value(-0.7)]
        bias = target.Value(0.1)
        # Pre-seed stale garbage gradients to ensure train_tiny_mlp_step zeros them!
        weights[0].grad = 999.0
        bias.grad = -999.0

        losses = []
        for _ in range(50):
            loss = target.train_tiny_mlp_step(weights, bias, [1.0, -0.5], target=0.85, lr=0.2)
            losses.append(loss)

        self.assertLess(losses[-1], losses[0] * 0.05)
        self.assertLess(losses[-1], 1e-3)


if __name__ == "__main__":
    unittest.main()
