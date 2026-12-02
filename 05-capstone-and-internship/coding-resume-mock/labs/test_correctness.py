import asyncio
import importlib
import math
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
online_softmax_1d = TARGET.online_softmax_1d
online_softmax_2d = TARGET.online_softmax_2d
LRUPrefixBlockCache = TARGET.LRUPrefixBlockCache
TokenBucketLimiter = TARGET.TokenBucketLimiter
run_bounded_retries = TARGET.run_bounded_retries


class TestCodingResumeMockBundle(unittest.TestCase):
    def test_online_softmax_1d_and_2d_numerical_stability(self):
        # Huge shifted logits would overflow naive math.exp(x)
        xs = [10000.0, 10001.0, 9999.0]
        probs = online_softmax_1d(xs)
        self.assertAlmostEqual(sum(probs), 1.0, places=9)
        ref_raw = [math.exp(-1.0), math.exp(0.0), math.exp(-2.0)]
        ref_z = sum(ref_raw)
        for p, r in zip(probs, [v / ref_z for v in ref_raw]):
            self.assertAlmostEqual(p, r, places=9)

        mat = online_softmax_2d([[1000.0, 1000.0], [-5000.0, -4999.0]])
        self.assertAlmostEqual(mat[0][0], 0.5, places=9)
        self.assertAlmostEqual(sum(mat[1]), 1.0, places=9)
        self.assertGreater(mat[1][1], mat[1][0])

    def test_lru_prefix_block_cache_hits_and_evicts_oldest(self):
        cache = LRUPrefixBlockCache(capacity_blocks=3, block_size=2)
        cache.put_prefix([1, 2, 3, 4])  # inserts (1,2) and (1,2,3,4) -> size 2
        cache.put_prefix([9, 9])        # inserts (9,9) -> size 3 (full)
        # Touch (1,2) -> now MRU order is (1,2,3,4), (9,9), (1,2)
        self.assertEqual(cache.match_prefix([1, 2, 99, 99]), 2)
        # Inserting (7,8) must evict LRU (1,2,3,4) and keep (1,2) & (9,9)!
        ev = cache.put_prefix([7, 8])
        self.assertEqual(ev, 1)
        self.assertEqual(cache.match_prefix([1, 2, 3, 4]), 2)
        self.assertEqual(cache.match_prefix([9, 9]), 2)
        self.assertEqual(cache.match_prefix([7, 8]), 2)

    def test_token_bucket_rate_limiter_with_fake_clock(self):
        now = [10.0]
        bucket = TokenBucketLimiter(rate_per_sec=5.0, capacity=2.0, clock=lambda: now[0])
        self.assertTrue(bucket.allow(1.0))
        self.assertTrue(bucket.allow(1.0))
        self.assertFalse(bucket.allow(1.0))  # exhausted
        # Clock jump backwards must never break, go negative, or rewind _last_ts
        now[0] = 8.0
        self.assertFalse(bucket.allow(1.0))
        # Advance by 0.25s past 10.0 -> +1.25 tokens (exact in IEEE-754 binary float)
        now[0] = 10.25
        self.assertTrue(bucket.allow(1.0))
        self.assertFalse(bucket.allow(1.0))
        # Large advance caps at capacity=2.0
        now[0] = 100.0
        self.assertTrue(bucket.allow(2.0))
        self.assertFalse(bucket.allow(0.1))

    def test_async_bounded_retries_bounds_concurrency_and_preserves_order(self):
        async def run():
            in_flight = 0
            peak = 0
            attempts = [0, 0, 0, 0]

            def make_task(idx: int):
                async def _work() -> int:
                    nonlocal in_flight, peak
                    in_flight += 1
                    peak = max(peak, in_flight)
                    try:
                        attempts[idx] += 1
                        await asyncio.sleep(0.01)
                        if idx == 1 and attempts[idx] == 1:
                            raise RuntimeError("transient_error")
                        return idx * 10
                    finally:
                        in_flight -= 1

                return _work

            res = await run_bounded_retries(
                [make_task(i) for i in range(4)],
                max_concurrency=2,
                timeout_s=0.2,
                max_retries=2,
                base_backoff_s=0.005,
            )
            self.assertEqual(res, [0, 10, 20, 30])
            self.assertLessEqual(peak, 2)
            self.assertEqual(attempts[1], 2)

        asyncio.run(run())

    def test_async_runner_releases_semaphore_during_backoff_and_propagates_cancel(self):
        async def run():
            # With max_concurrency=1, task 0 fails fast and backs off for 0.08s.
            # Task 1 MUST run and finish DURING task 0's backoff sleep!
            events: list[str] = []
            t0_calls = 0

            async def flaky_first() -> str:
                nonlocal t0_calls
                t0_calls += 1
                if t0_calls == 1:
                    events.append("t0_fail")
                    raise ValueError("retry_me")
                events.append("t0_ok")
                return "A"

            async def fast_second() -> str:
                events.append("t1_ok")
                return "B"

            out = await run_bounded_retries(
                [flaky_first, fast_second],
                max_concurrency=1,
                timeout_s=0.2,
                max_retries=1,
                base_backoff_s=0.06,
            )
            self.assertEqual(out, ["A", "B"])
            self.assertEqual(events, ["t0_fail", "t1_ok", "t0_ok"])

            # Verify CancelledError is strictly propagated, not swallowed as a retryable error
            started = asyncio.Event()

            async def hang():
                started.set()
                await asyncio.sleep(5.0)
                return "never"

            task = asyncio.create_task(
                run_bounded_retries([hang], max_concurrency=1, timeout_s=2.0, max_retries=3)
            )
            waiter = asyncio.create_task(started.wait())
            done, pending = await asyncio.wait({task, waiter}, return_when=asyncio.FIRST_COMPLETED)
            for p in pending:
                if p is waiter:
                    p.cancel()
            if task in done:
                await task
                self.fail("Task finished before cancellation could be tested")
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
