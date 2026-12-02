import importlib
import os
import sys
import unittest
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

tiled_gemm_forward = mod.tiled_gemm_forward
count_smem_bank_conflicts = mod.count_smem_bank_conflicts
analyze_smem_column_access = mod.analyze_smem_column_access
parallel_tree_reduce_sum = mod.parallel_tree_reduce_sum


class TestCudaGemmOpt(unittest.TestCase):
    def test_tiled_gemm_non_multiple_shapes_and_global_reuse(self):
        torch.manual_seed(42)
        a = torch.randn(53, 67)
        b = torch.randn(67, 41)
        out, stats = tiled_gemm_forward(a, b, block_m=16, block_n=16, block_k=16)
        self.assertTrue(torch.allclose(out, a @ b, atol=1e-4, rtol=1e-4))
        self.assertGreater(stats["reuse_factor"], 10.0)

        # Exact divisible square case: 64x64 with tile=16 -> exact 16x global read reduction
        a2 = torch.randn(64, 64)
        b2 = torch.randn(64, 64)
        out2, stats2 = tiled_gemm_forward(a2, b2, block_m=16, block_n=16, block_k=16)
        self.assertTrue(torch.allclose(out2, a2 @ b2, atol=1e-4, rtol=1e-4))
        self.assertAlmostEqual(stats2["reuse_factor"], 16.0, places=5)

    def test_32_bank_conflict_elimination_and_broadcast_rule(self):
        # Naive smem[tx][0] with stride=32 -> 32-way conflict
        naive = analyze_smem_column_access(32, 32, col_padding=0)
        self.assertEqual(naive["max_way"], 32)
        self.assertFalse(naive["conflict_free"])

        # +1 padded smem[tx][0] with stride=33 -> 0 conflict (1-way across all 32 banks)
        padded = analyze_smem_column_access(32, 32, col_padding=1)
        self.assertEqual(padded["max_way"], 1)
        self.assertTrue(padded["conflict_free"])
        self.assertEqual(padded["active_banks"], 32)

        # Broadcast: all 32 threads reading the EXACT same word address 7 -> 1-way conflict-free!
        bcast = count_smem_bank_conflicts([7] * 32, num_banks=32)
        self.assertEqual(bcast["max_way"], 1)
        self.assertTrue(bcast["conflict_free"])

    def test_parallel_tree_reduce_sum_exact_and_log2_steps(self):
        vals = [float(i) for i in range(1, 101)]  # 100 elements -> ceil(log2(100)) = 7 steps
        total, steps = parallel_tree_reduce_sum(vals)
        self.assertAlmostEqual(total, 5050.0, places=5)
        self.assertEqual(steps, 7)


if __name__ == "__main__":
    unittest.main()
