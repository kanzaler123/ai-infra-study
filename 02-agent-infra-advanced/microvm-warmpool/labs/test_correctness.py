"""Correctness test suite for microvm-warmpool Kata."""

from __future__ import annotations

import asyncio
import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
SimulatedVMBackend = MOD.SimulatedVMBackend
WarmPool = MOD.WarmPool
estimate_pool_size = MOD.estimate_pool_size
percentile = MOD.percentile
run_latency_comparison = MOD.run_latency_comparison


class TestMicroVMWarmPool(unittest.TestCase):
    def test_littles_law_sizing_and_percentile(self):
        self.assertEqual(estimate_pool_size(arrival_rate_rps=10.0, boot_time_s=0.5, burst_buffer=3), 8)
        self.assertEqual(percentile([10.0, 20.0, 30.0, 40.0, 50.0], 50), 30.0)
        self.assertEqual(percentile([10.0, 20.0, 30.0, 40.0, 50.0], 95), 50.0)
        self.assertEqual(percentile([], 95), 0.0)

    def test_warm_hit_destroy_on_release_and_replenish(self):
        async def _run():
            backend = SimulatedVMBackend(boot_latency_s=0.015, destroy_latency_s=0.001)
            pool = WarmPool(backend, target_size=3, max_boot_concurrency=3)
            await pool.start()
            self.assertEqual(pool.ready_count, 3)

            inst1 = await pool.acquire()
            self.assertTrue(inst1.from_warm_pool)
            self.assertEqual(pool.pool_hits, 1)
            await pool.release(inst1)
            self.assertTrue(inst1.tainted)
            self.assertTrue(inst1.destroyed)
            self.assertIn(inst1.sandbox_id, backend.destroyed_ids)

            # Wait briefly for async replenisher to restore target_size
            await asyncio.sleep(0.06)
            self.assertEqual(pool.ready_count, 3)

            # Next acquire MUST be a brand-new sandbox_id (zero reuse!)
            inst2 = await pool.acquire()
            self.assertNotEqual(inst2.sandbox_id, inst1.sandbox_id)
            await pool.release(inst2)
            await pool.close()
            self.assertEqual(pool.ready_count, 0)

        asyncio.run(_run())

    def test_burst_exceeding_watermark_gracefully_falls_back_to_cold_boot(self):
        async def _run():
            backend = SimulatedVMBackend(boot_latency_s=0.015, destroy_latency_s=0.001)
            pool = WarmPool(backend, target_size=2, max_boot_concurrency=4)
            await pool.start()

            # Burst of 5 simultaneous acquires > target_size=2
            leased = await asyncio.gather(*(pool.acquire() for _ in range(5)))
            self.assertEqual(len({x.sandbox_id for x in leased}), 5)
            self.assertEqual(pool.pool_hits, 2)
            self.assertEqual(pool.cold_fallbacks, 3)
            for inst in leased:
                await pool.release(inst)
            await pool.close()

        asyncio.run(_run())

    def test_latency_comparison_shows_warm_p95_drastically_beats_cold_p95(self):
        res = asyncio.run(run_latency_comparison(n_requests=8, target_size=6, boot_latency_s=0.03))
        self.assertGreater(res["cold_p95_ms"], 20.0)
        self.assertLess(res["warm_p95_ms"], res["cold_p95_ms"] * 0.5)
        self.assertGreaterEqual(res["pool_hits"], 6)
        self.assertGreater(res["speedup"], 2.0)


if __name__ == "__main__":
    unittest.main()
