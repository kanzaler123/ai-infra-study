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

ring_allreduce_simulate = mod.ring_allreduce_simulate
ring_allreduce_time_s = mod.ring_allreduce_time_s
megatron_tp_mlp_forward = mod.megatron_tp_mlp_forward


class TestNCCLAnd3DParallel(unittest.TestCase):
    def test_ring_allreduce_exact_sum_and_bandwidth_volume(self):
        torch.manual_seed(0)
        world = 4
        rank_tensors = [torch.randn(128) for _ in range(world)]
        expected = sum(rank_tensors)

        out_list, stats = ring_allreduce_simulate(rank_tensors)
        self.assertEqual(len(out_list), world)
        for r, out in enumerate(out_list):
            self.assertTrue(torch.allclose(out, expected, atol=1e-5, rtol=1e-5), f"Rank {r} mismatch")

        self.assertEqual(stats["total_steps"], 2 * (world - 1))
        tensor_bytes = 128 * 4
        self.assertAlmostEqual(stats["bytes_sent_per_rank"], 2 * (world - 1) / world * tensor_bytes, places=4)
        self.assertAlmostEqual(stats["bytes_sent_per_rank"], stats["theory_bytes_per_rank"], places=4)

    def test_ring_alpha_beta_time_formula(self):
        t = ring_allreduce_time_s(tensor_bytes=100_000_000, world_size=8, latency_s=1e-6, link_bw_bytes_s=50e9)
        expected = 2 * 7 * 1e-6 + 2 * (7 / 8) * (100_000_000 / 50e9)
        self.assertAlmostEqual(t, expected, places=10)

    def test_megatron_tp_mlp_exact_forward_and_backward_equivalence(self):
        torch.manual_seed(42)
        b, d, h = 8, 32, 128
        x_ref = torch.randn(b, d, requires_grad=True)
        w1_ref = torch.randn(d, h, requires_grad=True)
        w2_ref = torch.randn(h, d, requires_grad=True)
        target = torch.randn(b, d)

        y_ref = F.gelu(x_ref @ w1_ref) @ w2_ref
        F.mse_loss(y_ref, target).backward()

        x_tp = x_ref.detach().clone().requires_grad_(True)
        w1_tp = w1_ref.detach().clone().requires_grad_(True)
        w2_tp = w2_ref.detach().clone().requires_grad_(True)
        y_tp, info = megatron_tp_mlp_forward(x_tp, w1_tp, w2_tp, tp_size=4)
        F.mse_loss(y_tp, target).backward()

        self.assertEqual(info["allreduce_count"], 1)
        self.assertTrue(torch.allclose(y_tp, y_ref, atol=1e-4, rtol=1e-4))
        self.assertTrue(torch.allclose(x_tp.grad, x_ref.grad, atol=1e-4, rtol=1e-4))
        self.assertTrue(torch.allclose(w1_tp.grad, w1_ref.grad, atol=1e-4, rtol=1e-4))
        self.assertTrue(torch.allclose(w2_tp.grad, w2_ref.grad, atol=1e-4, rtol=1e-4))


if __name__ == "__main__":
    unittest.main()
