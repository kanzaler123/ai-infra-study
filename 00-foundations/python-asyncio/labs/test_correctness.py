import asyncio
import importlib
import os
import time
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
run_bounded_tasks = mod.run_bounded_tasks
measure_event_loop_lag = mod.measure_event_loop_lag


class TestAsyncScheduler(unittest.TestCase):
    def test_concurrency_limit_and_order_preserved(self):
        in_flight = 0
        peak = 0

        async def _run():
            nonlocal in_flight, peak

            def make_job(idx: int):
                async def job():
                    nonlocal in_flight, peak
                    in_flight += 1
                    peak = max(peak, in_flight)
                    await asyncio.sleep(0.01 + (idx % 3) * 0.004)
                    in_flight -= 1
                    return idx * 10

                return job

            tasks = [(f"t{i}", make_job(i)) for i in range(25)]
            res = await run_bounded_tasks(tasks, max_concurrency=5, timeout_s=0.5)
            self.assertEqual(len(res), 25)
            self.assertEqual([r.task_id for r in res], [f"t{i}" for i in range(25)])
            self.assertEqual([r.value for r in res], [i * 10 for i in range(25)])
            self.assertTrue(all(r.ok for r in res))
            self.assertLessEqual(peak, 5)
            self.assertGreaterEqual(peak, 2)

        asyncio.run(_run())

    def test_retry_recovers_and_releases_semaphore_during_backoff(self):
        calls = {"flaky": 0}
        events: list[str] = []

        async def _run():
            async def flaky():
                calls["flaky"] += 1
                if calls["flaky"] == 1:
                    events.append("flaky_fail_1")
                    raise RuntimeError("transient 503")
                events.append("flaky_ok")
                return "recovered"

            async def fast():
                events.append("fast_ok")
                return "fast"

            # max_concurrency=1 with long backoff (0.12s): if flaky releases semaphore
            # during backoff sleep, `fast` MUST finish before `flaky` retries!
            res = await run_bounded_tasks(
                [("flaky", flaky), ("fast", fast)],
                max_concurrency=1,
                max_retries=2,
                backoff_base_s=0.12,
                timeout_s=0.5,
            )
            self.assertTrue(res[0].ok and res[0].value == "recovered")
            self.assertEqual(res[0].attempts, 2)
            self.assertTrue(res[1].ok and res[1].value == "fast")
            self.assertEqual(
                events[:2],
                ["flaky_fail_1", "fast_ok"],
                "Backoff sleep must run OUTSIDE `async with sem:` so fast tasks are not starved!",
            )

        asyncio.run(_run())

    def test_timeout_and_cancellation_propagates(self):
        async def _run():
            async def slow():
                await asyncio.sleep(1.0)
                return "late"

            res = await run_bounded_tasks([("slow", slow)], timeout_s=0.02, max_retries=0)
            self.assertFalse(res[0].ok)
            self.assertIn("TimeoutError", res[0].error or "")
            self.assertEqual(res[0].attempts, 1)

            async def cancel_target():
                await asyncio.sleep(2.0)

            task = asyncio.create_task(run_bounded_tasks([("c", cancel_target)], timeout_s=5.0))
            await asyncio.sleep(0.015)
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task

        asyncio.run(_run())

    def test_invalid_arguments_raise_value_error(self):
        async def _noop():
            return 1

        async def _run():
            with self.assertRaises(ValueError):
                await run_bounded_tasks([("a", _noop)], max_concurrency=0)
            with self.assertRaises(ValueError):
                await run_bounded_tasks([("a", _noop)], max_retries=-1)

        asyncio.run(_run())

    def test_event_loop_lag_detects_sync_block_vs_to_thread(self):
        async def _run():
            async def sync_blocker():
                time.sleep(0.07)

            async def offloaded_blocker():
                await asyncio.to_thread(time.sleep, 0.07)

            lag_bad = await measure_event_loop_lag(sync_blocker(), probe_interval_s=0.01)
            lag_good = await measure_event_loop_lag(offloaded_blocker(), probe_interval_s=0.01)
            self.assertGreater(lag_bad, 35.0)
            self.assertLess(lag_good, lag_bad * 0.6)

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
