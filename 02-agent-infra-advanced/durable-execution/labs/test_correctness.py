"""Correctness test suite for durable-execution Kata."""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
DurableRunEngine = MOD.DurableRunEngine
SuspendedRunError = MOD.SuspendedRunError
make_idempotency_key = MOD.make_idempotency_key


class TestDurableExecution(unittest.TestCase):
    def test_idempotency_key_deterministic_and_unique(self):
        k1 = make_idempotency_key("run-1", "step-charge")
        k2 = make_idempotency_key("run-1", "step-charge")
        k3 = make_idempotency_key("run-2", "step-charge")
        self.assertEqual(k1, k2)
        self.assertNotEqual(k1, k3)
        self.assertEqual(len(k1), 24)

    def test_crash_and_replay_zero_duplicate_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "wal.db"
            side_effects = {"step1": 0, "step2": 0, "step3": 0}

            def workflow(engine, *, crash_on_step2: bool = False):
                r1 = engine.run_step("run-001", "step1", lambda: self._inc(side_effects, "step1", "logs_ok"))
                if crash_on_step2:
                    raise SystemExit("Simulated SIGKILL before step2 commits")
                r2 = engine.run_step("run-001", "step2", lambda: self._inc(side_effects, "step2", f"patched:{r1}"))
                r3 = engine.run_step("run-001", "step3", lambda: self._inc(side_effects, "step3", f"tested:{r2}"))
                return r3

            with DurableRunEngine(db_path) as eng1:
                with self.assertRaises(SystemExit):
                    workflow(eng1, crash_on_step2=True)

            with DurableRunEngine(db_path) as eng2:
                final_res = workflow(eng2, crash_on_step2=False)

            self.assertEqual(final_res, "tested:patched:logs_ok")
            self.assertEqual(side_effects, {"step1": 1, "step2": 1, "step3": 1})

    def test_failed_step_is_not_cached_and_retries_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "retry.db"
            attempts = {"n": 0}

            def flaky_activity():
                attempts["n"] += 1
                if attempts["n"] == 1:
                    raise RuntimeError("transient 503")
                return {"ok": True, "attempt": attempts["n"]}

            with DurableRunEngine(db_path) as eng:
                with self.assertRaises(RuntimeError):
                    eng.run_step("run-retry", "fetch", flaky_activity)
                done, _ = eng.get_completed("run-retry", "fetch")
                self.assertFalse(done)
                res = eng.run_step("run-retry", "fetch", flaky_activity)
                self.assertEqual(res, {"ok": True, "attempt": 2})
                res_again = eng.run_step("run-retry", "fetch", flaky_activity)
                self.assertEqual(res_again, {"ok": True, "attempt": 2})
                self.assertEqual(attempts["n"], 2)

    def test_stateless_hitl_approval_suspend_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "hitl.db"
            executed = {"prepare": 0, "deploy": 0}

            def deploy_flow(eng):
                plan = eng.run_step("run-hitl", "prepare", lambda: self._inc(executed, "prepare", "build-v2"))
                decision = eng.wait_approval("run-hitl", "approve_prod", "Deploy build-v2 to prod?")
                if not decision["approved"]:
                    return "aborted"
                return eng.run_step("run-hitl", "deploy", lambda: self._inc(executed, "deploy", f"live:{plan}"))

            with DurableRunEngine(db_path) as eng1:
                with self.assertRaises(SuspendedRunError) as ctx:
                    deploy_flow(eng1)
                self.assertEqual(ctx.exception.step_id, "approve_prod")

            # Process exited; hours later an operator grants approval in a new process
            with DurableRunEngine(db_path) as eng2:
                eng2.grant_approval("run-hitl", "approve_prod", approved=True, reviewer="alice")
                result = deploy_flow(eng2)

            self.assertEqual(result, "live:build-v2")
            self.assertEqual(executed, {"prepare": 1, "deploy": 1})

    @staticmethod
    def _inc(counter: dict[str, int], key: str, value: str) -> str:
        counter[key] += 1
        return value


if __name__ == "__main__":
    unittest.main()
