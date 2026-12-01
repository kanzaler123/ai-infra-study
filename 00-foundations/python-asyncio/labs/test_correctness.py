import asyncio
import unittest

from starter import run_bounded_tasks


class TestAsyncScheduler(unittest.TestCase):
    def test_concurrency_limit_respected(self):
        in_flight = 0
        peak = 0

        async def _run():
            nonlocal in_flight, peak

            async def job():
                nonlocal in_flight, peak
                in_flight += 1
                peak = max(peak, in_flight)
                await asyncio.sleep(0.01)
                in_flight -= 1
                return 42

            tasks = [(f"t{i}", job) for i in range(25)]
            res = await run_bounded_tasks(tasks, max_concurrency=5, timeout_s=0.5)
            self.assertEqual(len(res), 25)
            self.assertTrue(all(r.ok and r.value == 42 for r in res))
            self.assertLessEqual(peak, 5)
            self.assertGreaterEqual(peak, 2)

        asyncio.run(_run())

    def test_retry_recovers_transient_failure(self):
        calls = {"flaky": 0}

        async def _run():
            async def flaky():
                calls["flaky"] += 1
                if calls["flaky"] < 3:
                    raise RuntimeError("transient 503")
                return "ok"

            res = await run_bounded_tasks([("flaky", flaky)], max_retries=2, backoff_base_s=0.005)
            self.assertTrue(res[0].ok)
            self.assertEqual(res[0].attempts, 3)

        asyncio.run(_run())

    def test_timeout_and_cancellation_propagates(self):
        async def _run():
            async def slow():
                await asyncio.sleep(1.0)
                return "late"

            res = await run_bounded_tasks([("slow", slow)], timeout_s=0.02, max_retries=0)
            self.assertFalse(res[0].ok)
            self.assertIn("TimeoutError", res[0].error or "")

            async def cancel_target():
                await asyncio.sleep(2.0)

            task = asyncio.create_task(run_bounded_tasks([("c", cancel_target)], timeout_s=5.0))
            await asyncio.sleep(0.01)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
