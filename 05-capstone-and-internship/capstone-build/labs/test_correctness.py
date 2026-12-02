import asyncio
import importlib
import json
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
WorkerState = TARGET.WorkerState
ServingRequest = TARGET.ServingRequest
compile_stable_prefix = TARGET.compile_stable_prefix
PrefixAwareRouter = TARGET.PrefixAwareRouter
validate_constrained_json = TARGET.validate_constrained_json
MiniAgenticServingPipeline = TARGET.MiniAgenticServingPipeline


class TestCapstoneServingPipeline(unittest.TestCase):
    def test_stable_prefix_ignores_tool_dict_insertion_order(self):
        p1, h1 = compile_stable_prefix("Be precise.", {"read": "r", "bash": "b", "edit": "e"})
        p2, h2 = compile_stable_prefix("Be precise.", {"edit": "e", "bash": "b", "read": "r"})
        self.assertEqual(p1, p2)
        self.assertEqual(h1, h2)

    def test_prefix_router_hits_cache_and_spills_hotspots(self):
        w0 = WorkerState("w0", capacity=4, active_load=0, cached_prefixes={"pfxA"})
        w1 = WorkerState("w1", capacity=4, active_load=0, cached_prefixes=set())
        router = PrefixAwareRouter([w0, w1], alpha=1.0, beta=1.5)

        # Moderate load (2/4 -> score 1.0 - 0.75 = 0.25 > 0.0): sticks to cached w0!
        w0.active_load = 2
        chosen, hit = router.route("pfxA")
        self.assertEqual(chosen.worker_id, "w0")
        self.assertTrue(hit)

        # Hotspot load (3/4 -> score 1.0 - 1.125 = -0.125 < 0.0): spills over to idle w1!
        w0.active_load = 3
        chosen2, hit2 = router.route("pfxA")
        self.assertEqual(chosen2.worker_id, "w1")
        self.assertFalse(hit2)

        # Full cluster returns (None, False)
        w0.active_load, w1.active_load = 4, 4
        self.assertEqual(router.route("pfxA"), (None, False))

    def test_constrained_json_guard(self):
        ok = validate_constrained_json('{"thought":"check","tool":"pytest"}', ("thought", "tool"))
        self.assertEqual(ok["tool"], "pytest")
        for bad in ("not json", '["list"]', '{"thought":"only"}', '{"thought":" ","tool":"x"}'):
            with self.assertRaises(ValueError):
                validate_constrained_json(bad, ("thought", "tool"))

    def test_end_to_end_pipeline_admission_cache_and_zero_slot_leak(self):
        async def run():
            workers = [WorkerState("w0", capacity=2), WorkerState("w1", capacity=2)]
            router = PrefixAwareRouter(workers)

            async def backend(wid: str, prompt: str, pfx: str) -> str:
                await asyncio.sleep(0.02)
                if "BAD_JSON" in prompt:
                    return "{broken"
                if "BOOM" in prompt:
                    raise RuntimeError("gpu_oom")
                return json.dumps({"thought": "ok", "tool": f"run_on_{wid}"})

            pipe = MiniAgenticServingPipeline(router, max_concurrent=2, backend_fn=backend)
            tools = {"bash": "run", "read": "open"}

            # 1) Cold request warms w0
            r1 = await pipe.handle_request(ServingRequest("r1", "SYS", tools, "q1", ("thought", "tool")))
            self.assertEqual(r1.status, "OK")
            self.assertFalse(r1.cache_hit)

            # 2) Warm follow-up hits the cached worker
            r2 = await pipe.handle_request(ServingRequest("r2", "SYS", tools, "q2", ("thought", "tool")))
            self.assertEqual(r2.status, "OK")
            self.assertTrue(r2.cache_hit)
            self.assertEqual(r2.worker_id, r1.worker_id)

            # 3) Burst 4 concurrent requests against max_concurrent=2 -> 2 accepted, 2 early-rejected
            burst = await asyncio.gather(
                pipe.handle_request(ServingRequest("b1", "SYS", tools, "q", ("thought", "tool"))),
                pipe.handle_request(ServingRequest("b2", "SYS", tools, "BAD_JSON", ("thought", "tool"))),
                pipe.handle_request(ServingRequest("b3", "SYS", tools, "q", ("thought", "tool"))),
                pipe.handle_request(ServingRequest("b4", "SYS", tools, "q", ("thought", "tool"))),
            )
            statuses = [b.status for b in burst]
            self.assertEqual(statuses.count("REJECTED_OVERLOAD"), 2)
            self.assertIn("SCHEMA_ERROR", statuses)
            self.assertIn("OK", statuses)

            # 4) Backend error handled cleanly without leaking slots
            r_err = await pipe.handle_request(ServingRequest("e1", "SYS", tools, "BOOM", ("thought", "tool")))
            self.assertEqual(r_err.status, "BACKEND_ERROR")
            self.assertEqual(pipe.in_flight, 0)
            self.assertTrue(all(w.active_load == 0 for w in workers))

        asyncio.run(run())

    def test_cancellation_releases_worker_load_and_inflight(self):
        async def run():
            w0 = WorkerState("w0", capacity=1)
            router = PrefixAwareRouter([w0])
            started = asyncio.Event()

            async def slow_backend(wid: str, prompt: str, pfx: str) -> str:
                started.set()
                await asyncio.sleep(5.0)
                return '{"thought":"late","tool":"x"}'

            pipe = MiniAgenticServingPipeline(router, max_concurrent=1, backend_fn=slow_backend)
            task = asyncio.create_task(
                pipe.handle_request(ServingRequest("c1", "SYS", {"a": "1"}, "slow", ("thought", "tool")))
            )
            waiter = asyncio.create_task(started.wait())
            done, pending = await asyncio.wait({task, waiter}, return_when=asyncio.FIRST_COMPLETED)
            for p in pending:
                if p is waiter:
                    p.cancel()
            if task in done:
                await task  # Propagate NotImplementedError immediately in exercise mode!
                self.fail("Task finished before cancellation could be tested")
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await task
            self.assertEqual(pipe.in_flight, 0)
            self.assertEqual(w0.active_load, 0)

        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
