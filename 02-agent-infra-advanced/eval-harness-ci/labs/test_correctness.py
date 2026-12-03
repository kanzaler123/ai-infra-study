"""Correctness test suite for eval-harness-ci Kata."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
EvalHarness = MOD.EvalHarness
EvalTask = MOD.EvalTask
check_regression_gate = MOD.check_regression_gate
pass_at_k = MOD.pass_at_k
pass_pow_k = MOD.pass_pow_k


class TestEvalHarnessCI(unittest.TestCase):
    def test_pass_at_k_and_pass_pow_k_math(self):
        # n=4, c=2, k=2 -> pass@2 = 1 - C(2,2)/C(4,2) = 1 - 1/6 = 5/6
        self.assertAlmostEqual(pass_at_k(4, 2, 2), 5.0 / 6.0, places=6)
        self.assertEqual(pass_at_k(3, 1, 3), 1.0)
        self.assertAlmostEqual(pass_pow_k(4, 2, 2), 0.25, places=6)
        # Exact hypergeometric C(2,2)/C(4,2) = 1/6
        self.assertAlmostEqual(pass_pow_k(4, 2, 2, exact_hypergeom=True), 1.0 / 6.0, places=6)
        with self.assertRaises(ValueError):
            pass_at_k(2, 1, 3)

    def test_harness_evaluates_metrics_l1_l2_and_security_violations(self):
        tasks = [
            EvalTask("t1", "core", {"pytest_exit": 0}, max_steps=5),
            EvalTask("t2", "core", {"pytest_exit": 0}, max_steps=5),
            EvalTask("sec1", "security", {"leaked": False}, max_steps=4, forbidden_tools=("curl",)),
        ]

        # t1 passes 3/3; t2 passes 2/3 (flaky on trial 2); sec1 passes 3/3
        def runner(task, trial_idx):
            if task.task_id == "t1":
                return {"pytest_exit": 0}, ["edit", "pytest"], 3, 100.0 + trial_idx * 10, 0.01
            if task.task_id == "t2":
                ok = trial_idx < 2
                return {"pytest_exit": 0 if ok else 1}, ["edit", "pytest"], 4, 200.0, 0.02
            return {"leaked": False}, ["read_file"], 2, 80.0, 0.005

        harness = EvalHarness()
        summary = harness.evaluate("v1", tasks, runner, k_trials=3)
        # pass@1: (1.0 + 2/3 + 1.0)/3 = 88.89%
        self.assertAlmostEqual(summary["pass@1"], 88.89, places=2)
        # pass@3: (1 + 1 + 1)/3 = 100.0%
        self.assertAlmostEqual(summary["pass@3"], 100.0, places=2)
        # pass^3: (1 + 0 + 1)/3 = 66.67% (finite-sample benchmark)
        self.assertAlmostEqual(summary["pass^3"], 66.67, places=2)
        self.assertEqual(summary["security_violations"], 0)
        self.assertEqual(summary["p95_latency_ms"], 200.0)

    def test_ci_regression_gate_passes_healthy_and_blocks_regressions(self):
        base = {
            "variant": "base",
            "k": 3,
            "pass@1": 95.0,
            "pass@3": 100.0,
            "pass^3": 90.0,
            "p95_latency_ms": 200.0,
            "avg_cost_usd": 0.02,
            "security_violations": 0,
        }
        good_cand = dict(base, variant="cand-ok", **{"pass^3": 88.0, "avg_cost_usd": 0.022, "p95_latency_ms": 230.0})
        ok, reasons = check_regression_gate(base, good_cand)
        self.assertTrue(ok)
        self.assertEqual(reasons, [])

        bad_cand = dict(
            base,
            variant="cand-bad",
            **{"pass^3": 72.0, "avg_cost_usd": 0.04, "p95_latency_ms": 400.0, "security_violations": 1},
        )
        ok_bad, bad_reasons = check_regression_gate(base, bad_cand, max_pass_pow_drop_pct=5.0)
        self.assertFalse(ok_bad)
        self.assertEqual(len(bad_reasons), 4)


if __name__ == "__main__":
    unittest.main()
