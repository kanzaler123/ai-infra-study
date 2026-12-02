import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
compute_row_major_strides = mod.compute_row_major_strides
tensor_linear_offset = mod.tensor_linear_offset
CacheLineSimulator = mod.CacheLineSimulator
simulate_matrix_traversal = mod.simulate_matrix_traversal
simulate_gemm_cache = mod.simulate_gemm_cache
detect_false_sharing = mod.detect_false_sharing


class TestCppMemoryCache(unittest.TestCase):
    def test_row_major_strides_and_linear_offset(self):
        strides = compute_row_major_strides((2, 3, 4))
        self.assertEqual(strides, (12, 4, 1))
        self.assertEqual(tensor_linear_offset((1, 2, 3), strides), 1 * 12 + 2 * 4 + 3)
        # Transposed view (stride swap) + non-zero storage_offset
        self.assertEqual(tensor_linear_offset((2, 1), (1, 4), storage_offset=10), 16)
        with self.assertRaises(ValueError):
            compute_row_major_strides(())

    def test_cache_line_simulator_lru_and_64b_granularity(self):
        sim = CacheLineSimulator(num_sets=1, ways=2, line_size_bytes=64)
        # 16 sequential float32 values (0..60 bytes) fit in ONE 64B cache line -> 1 miss, 15 hits!
        for i in range(16):
            hit = sim.access(i * 4)
            self.assertEqual(hit, i != 0)
        self.assertEqual(sim.misses, 1)
        self.assertEqual(sim.hits, 15)

        # Load line 1 and line 2 into 2-way set -> evicts line 0 (LRU)
        self.assertFalse(sim.access(64))
        self.assertFalse(sim.access(128))
        self.assertFalse(sim.access(0))  # line 0 was evicted

    def test_row_major_vs_col_major_miss_rate_cliff(self):
        # 64 x 64 float32 matrix = 16 KB > 2 KB simulated L1 cache (8 sets x 4 ways x 64B)
        row_res = simulate_matrix_traversal(64, 64, order="row", num_sets=8, ways=4)
        col_res = simulate_matrix_traversal(64, 64, order="col", num_sets=8, ways=4)

        # Row-major: 1 miss per 16 floats = exactly 6.25% miss rate!
        self.assertAlmostEqual(row_res["miss_rate"], 1.0 / 16.0, places=4)
        # Column-major on 256B row stride thrashes L1 -> near 100% miss rate!
        self.assertGreater(col_res["miss_rate"], 0.90)
        self.assertGreater(col_res["misses"], row_res["misses"] * 10)

    def test_gemm_loop_order_and_tiled_hit_rate(self):
        # N=64 float32 matrix = 16 KB > 4 KB mini L1 (8 sets x 8 ways x 64B),
        # while BS=16 aligns to 1 full 64B cache line (16 floats) and 16x16 tile = 1 KB < 4 KB L1!
        ijk = simulate_gemm_cache(64, mode="ijk", num_sets=8, ways=8)
        ikj = simulate_gemm_cache(64, mode="ikj", num_sets=8, ways=8)
        tiled = simulate_gemm_cache(64, mode="tiled", block_size=16, num_sets=8, ways=8)

        # i-k-j slashes misses dramatically vs i-j-k, and 2D/3D tiling cuts misses by >2x further!
        self.assertLess(ikj["misses"], ijk["misses"] * 0.15)
        self.assertLess(tiled["misses"], ikj["misses"] * 0.5)
        self.assertGreater(tiled["hit_rate"], 0.98)

    def test_false_sharing_detection_unpadded_vs_alignas64(self):
        # Two adjacent 8-byte atomic counters share Cache Line 0
        unpadded = detect_false_sharing(
            {"thread0_cnt": 0, "thread1_cnt": 8, "thread2_cnt": 64},
            {"thread0_cnt": 8, "thread1_cnt": 8, "thread2_cnt": 8},
        )
        self.assertEqual(unpadded, [("thread0_cnt", "thread1_cnt", 0)])

        # alignas(64) places each counter in its own 64B cache line -> zero false sharing!
        padded = detect_false_sharing(
            {"thread0_cnt": 0, "thread1_cnt": 64, "thread2_cnt": 128},
            {"thread0_cnt": 8, "thread1_cnt": 8, "thread2_cnt": 8},
        )
        self.assertEqual(padded, [])


if __name__ == "__main__":
    unittest.main()
