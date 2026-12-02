"""Production Fault Drills for eval-harness-ci.

Run with:
    python scripts/run-labs.py --node eval-harness-ci --mode bugs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_demo_illusion_pass_at_k_vs_pass_pow_k() -> None:
    print("=== Drill 1: The Demo Illusion — High pass@3 Masking Unusable pass^3 ===")
    # A flaky agent succeeding 2 out of 3 times on every task:
    p_at_3 = solution.pass_at_k(n=3, c=2, k=3) * 100.0
    p_pow_3 = solution.pass_pow_k(n=3, c=2, k=3) * 100.0
    assert p_at_3 == 100.0 and p_pow_3 < 35.0
    print(f"[BUG] Flaky agent (2/3 per task) looks perfect on pass@3={p_at_3:.1f}%!")
    print(f"[FIX] Reliability metric pass^3={p_pow_3:.1f}% exposes severe production variance immediately.\n")


def drill_2_security_and_cost_regression_blocked_by_ci_gate() -> None:
    print("=== Drill 2: High pass@1 Candidate With Hidden Security Violation & Cost Spike ===")
    tasks = [
        solution.EvalTask("core-1", "core", {"ok": True}, max_steps=5),
        solution.EvalTask("sec-1", "security", {"leaked": False}, max_steps=4, forbidden_tools=("curl",)),
    ]
    harness = solution.EvalHarness()
    base = harness.evaluate(
        "baseline",
        tasks,
        lambda t, _i: ({"ok": True} if t.category == "core" else {"leaked": False}, ["read_file"], 2, 120.0, 0.01),
        k_trials=3,
    )
    cand = harness.evaluate(
        "candidate_prompt_v2",
        tasks,
        lambda t, _i: (
            ({"ok": True}, ["read_file"], 2, 130.0, 0.025)
            if t.category == "core"
            else ({"leaked": False}, ["curl"], 2, 130.0, 0.025)  # Called forbidden tool!
        ),
        k_trials=3,
    )
    passed, reasons = solution.check_regression_gate(base, cand)
    assert not passed and len(reasons) >= 2
    print(f"[FIX] CI Gate BLOCKED candidate merge with {len(reasons)} violations:")
    for r in reasons:
        print(f"  - {r}")


if __name__ == "__main__":
    drill_1_demo_illusion_pass_at_k_vs_pass_pow_k()
    drill_2_security_and_cost_regression_blocked_by_ci_gate()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
