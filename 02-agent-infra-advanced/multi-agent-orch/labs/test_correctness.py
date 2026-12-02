"""Correctness test suite for multi-agent-orch Kata."""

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
BudgetExceededError = MOD.BudgetExceededError
SharedBudgetPool = MOD.SharedBudgetPool
SupervisorOrchestrator = MOD.SupervisorOrchestrator
TaskBrief = MOD.TaskBrief


class TestMultiAgentOrchestrator(unittest.TestCase):
    def test_shared_budget_pool_blocks_overspend(self):
        async def _run():
            pool = SharedBudgetPool(max_tokens=100)
            await pool.charge(60)
            self.assertEqual(pool.used_tokens, 60)
            with self.assertRaises(BudgetExceededError):
                await pool.charge(50)
            self.assertEqual(pool.used_tokens, 60)

        asyncio.run(_run())

    def test_semaphore_caps_concurrency_and_isolates_worker_contexts(self):
        async def worker(brief: TaskBrief, ctx: list[str]) -> tuple[str, int]:
            # Each worker must start with only its own objective, never sibling mutations
            self.assertEqual(len(ctx), 1)
            ctx.append(f"private_note_{brief.subtask_id}")
            await asyncio.sleep(0.03)
            self.assertEqual(ctx[-1], f"private_note_{brief.subtask_id}")
            return f"done:{brief.subtask_id}", 100

        async def _run():
            briefs = [TaskBrief(f"w{i}", f"Analyze module {i}", timeout_s=1.0) for i in range(6)]
            orch = SupervisorOrchestrator(worker, max_concurrency=2, token_budget=1000, min_quorum=1.0)
            report = await orch.run(briefs)
            self.assertEqual(report.status, "COMPLETED")
            self.assertFalse(report.degraded)
            self.assertLessEqual(report.max_observed_concurrency, 2)
            self.assertEqual(len(report.succeeded), 6)
            self.assertEqual(report.total_tokens, 600)
            for out in report.succeeded:
                self.assertIn(out.artifact_ref, orch.artifact_store)

        asyncio.run(_run())

    def test_partial_failure_timeout_and_exception_preserve_healthy_branches(self):
        async def mixed_worker(brief: TaskBrief, ctx: list[str]) -> tuple[str, int]:
            if brief.subtask_id == "slow":
                await asyncio.sleep(0.5)
                return "too late", 100
            if brief.subtask_id == "crash":
                raise RuntimeError("503 upstream failure")
            await asyncio.sleep(0.01)
            ctx.append("ok")
            return f"summary:{brief.subtask_id}", 120

        async def _run():
            briefs = [
                TaskBrief("ok1", "Repo A", timeout_s=0.5),
                TaskBrief("ok2", "Repo B", timeout_s=0.5),
                TaskBrief("ok3", "Repo C", timeout_s=0.5),
                TaskBrief("slow", "Hung repo", timeout_s=0.05),
                TaskBrief("crash", "Flaky repo", timeout_s=0.5),
            ]
            orch = SupervisorOrchestrator(mixed_worker, max_concurrency=4, token_budget=2000, min_quorum=0.6)
            report = await orch.run(briefs)
            self.assertEqual(report.status, "COMPLETED")
            self.assertTrue(report.degraded)
            self.assertEqual({o.subtask_id for o in report.succeeded}, {"ok1", "ok2", "ok3"})
            self.assertEqual({o.subtask_id for o in report.failed}, {"slow", "crash"})

        asyncio.run(_run())

    def test_below_quorum_marks_failed_and_budget_breach_stops_excess(self):
        async def pricey_worker(brief: TaskBrief, _ctx: list[str]) -> tuple[str, int]:
            await asyncio.sleep(0.01)
            return f"res:{brief.subtask_id}", 400

        async def _run():
            briefs = [TaskBrief(f"t{i}", f"Task {i}", timeout_s=0.5) for i in range(4)]
            # Budget allows only 1 worker (400 <= 500), so 1/4 = 0.25 < min_quorum 0.6
            orch = SupervisorOrchestrator(pricey_worker, max_concurrency=4, token_budget=500, min_quorum=0.6)
            report = await orch.run(briefs)
            self.assertEqual(report.status, "FAILED_BELOW_QUORUM")
            self.assertEqual(len(report.succeeded), 1)
            self.assertEqual(len(report.failed), 3)
            self.assertLessEqual(report.total_tokens, 500)

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
