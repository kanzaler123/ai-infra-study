import importlib
import os
import sys
import unittest
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

block_tiled_fused_softmax = mod.block_tiled_fused_softmax
block_tiled_fused_rmsnorm = mod.block_tiled_fused_rmsnorm


class TestTritonFusedOps(unittest.TestCase):
    def test_fused_softmax_all_negative_non_power_of_2_and_traffic(self):
        torch.manual_seed(0)
        # Non-power-of-2 N=137, shifted negative to catch wrong other=0.0 padding bugs
        x = torch.randn(12, 137, dtype=torch.float32) - 10.0
        ref = torch.softmax(x, dim=-1)

        out_single, stats_single = block_tiled_fused_softmax(x, block_size=256)
        self.assertTrue(torch.allclose(out_single, ref, atol=1e-6, rtol=1e-5))
        self.assertAlmostEqual(stats_single["traffic_reduction"], 4.0, places=6)

        # Multi-tile (block_size < N) still exact and reduces traffic by 8/3 >= 2.66x
        out_tiled, stats_tiled = block_tiled_fused_softmax(x, block_size=32)
        self.assertTrue(torch.allclose(out_tiled, ref, atol=1e-6, rtol=1e-5))
        self.assertGreater(stats_tiled["traffic_reduction"], 2.6)

    def test_fused_rmsnorm_fp16_outliers_and_3x_traffic_reduction(self):
        torch.manual_seed(7)
        x = torch.randn(16, 193, dtype=torch.float16)
        x[0, 5] = 300.0  # Would overflow FP16 if squared without FP32 cast
        w = torch.randn(193, dtype=torch.float16)

        xf = x.float()
        ref = (xf * torch.rsqrt(xf.pow(2).mean(dim=-1, keepdim=True) + 1e-6) * w.float()).to(torch.float16)

        out_single, stats_single = block_tiled_fused_rmsnorm(x, w, eps=1e-6, block_size=256)
        self.assertTrue(torch.isfinite(out_single).all())
        self.assertTrue(torch.allclose(out_single.float(), ref.float(), atol=2e-2, rtol=2e-2))
        self.assertGreater(stats_single["traffic_reduction"], 3.0)

        out_tiled, _ = block_tiled_fused_rmsnorm(x, w, eps=1e-6, block_size=48)
        self.assertTrue(torch.allclose(out_tiled.float(), ref.float(), atol=2e-2, rtol=2e-2))


if __name__ == "__main__":
    unittest.main()
