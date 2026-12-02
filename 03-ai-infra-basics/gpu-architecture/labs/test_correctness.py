import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

GPUArchSpec = mod.GPUArchSpec
calculate_sm_occupancy = mod.calculate_sm_occupancy
count_warp_memory_transactions = mod.count_warp_memory_transactions
tiling_hbm_traffic_report = mod.tiling_hbm_traffic_report
littles_law_bytes_in_flight = mod.littles_law_bytes_in_flight


class TestGPUArchitecture(unittest.TestCase):
    def test_sm_occupancy_register_and_smem_limiters(self):
        a100 = GPUArchSpec("A100", num_sms=108, max_warps_per_sm=64, max_blocks_per_sm=32, regs_per_sm=65536, smem_bytes_per_sm=164 * 1024)
        # 128 regs/thread * 256 threads = 32768 regs/block -> 2 blocks/SM -> 16 warps -> 25%
        res_reg = calculate_sm_occupancy(a100, threads_per_block=256, regs_per_thread=128, smem_bytes_per_block=16 * 1024)
        self.assertEqual(res_reg["active_blocks_per_sm"], 2)
        self.assertEqual(res_reg["active_warps_per_sm"], 16)
        self.assertAlmostEqual(res_reg["occupancy"], 0.25, places=6)
        self.assertEqual(res_reg["limiter"], "registers")

        # 64 KiB SMEM/block on 164 KiB SM -> 2 blocks/SM limited by shared_memory
        res_smem = calculate_sm_occupancy(a100, threads_per_block=256, regs_per_thread=32, smem_bytes_per_block=64 * 1024)
        self.assertEqual(res_smem["active_blocks_per_sm"], 2)
        self.assertEqual(res_smem["limiter"], "shared_memory")

    def test_coalesced_vs_strided_and_misaligned_transactions(self):
        # Coalesced: 32 threads x 4B starting at 0 -> 1 x 128B line, 4 x 32B sectors, 100% eff
        coal = count_warp_memory_transactions([i * 4 for i in range(32)], elem_bytes=4)
        self.assertEqual(coal["cache_lines_128b"], 1)
        self.assertEqual(coal["sectors_32b"], 4)
        self.assertAlmostEqual(coal["efficiency"], 1.0, places=6)

        # Misaligned by 4 bytes: spans 2 cache lines and 5 sectors (80% eff)
        mis = count_warp_memory_transactions([4 + i * 4 for i in range(32)], elem_bytes=4)
        self.assertEqual(mis["cache_lines_128b"], 2)
        self.assertEqual(mis["sectors_32b"], 5)
        self.assertAlmostEqual(mis["efficiency"], 128.0 / 160.0, places=6)

        # Stride 64 floats (256B): 32 separate 128B lines and 32 sectors -> 12.5% eff
        strided = count_warp_memory_transactions([i * 256 for i in range(32)], elem_bytes=4)
        self.assertEqual(strided["cache_lines_128b"], 32)
        self.assertEqual(strided["sectors_32b"], 32)
        self.assertAlmostEqual(strided["efficiency"], 0.125, places=6)

    def test_tiling_hbm_traffic_reduction_equals_tile_size(self):
        rep = tiling_hbm_traffic_report(1024, 1024, 1024, tile_size=32, elem_bytes=4)
        self.assertAlmostEqual(rep["reduction_factor"], 32.0, places=6)
        self.assertEqual(rep["naive_read_bytes"], 2 * (1024**3) * 4)
        self.assertEqual(rep["tiled_read_bytes"], rep["naive_read_bytes"] // 32)

    def test_littles_law_a100_bytes_in_flight(self):
        rep = littles_law_bytes_in_flight(hbm_bw_gb_s=2039.0, hbm_latency_ns=400.0, num_sms=108)
        self.assertAlmostEqual(rep["total_bytes_in_flight"], 815600.0, places=1)
        self.assertAlmostEqual(rep["bytes_per_sm"], 815600.0 / 108.0, places=2)
        self.assertEqual(rep["transactions_128b_per_sm"], 59)


if __name__ == "__main__":
    unittest.main()
