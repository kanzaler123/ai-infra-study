"""Production Fault Drills for minimal-harness.

Run with:
    python scripts/run-labs.py --node minimal-harness --mode bugs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_runaway_cost_without_budget_guard() -> None:
    print("=== Drill 1: Verbose LLM Cost Runaway vs BudgetGuard ===")
    reg = solution.ToolRegistry()
    reg.register("grep", lambda _: "match line 42")

    def expensive_llm(_msgs, _tools):
        return solution.LLMTurn(
            tool_calls=[{"id": "c1", "name": "grep", "args": {}}],
            prompt_tokens=1500,
            completion_tokens=300,
            cost_usd=0.06,
        )

    harness = solution.MinimalAgentHarness(
        expensive_llm,
        reg,
        budget=solution.BudgetConfig(max_steps=20, max_tokens=100_000, max_cost_usd=0.10),
    )
    res = harness.run("scan repo forever")
    assert res.final_state == solution.HarnessState.FAILED
    assert "max_cost" in (res.error or "")
    print(f"[FIX] BudgetGuard stopped runaway loop at step={res.steps}, cost=${res.total_cost_usd:.3f}: {res.error}\n")


def drill_2_nondeterministic_tools_and_tool_crash() -> None:
    print("=== Drill 2: Tool Order Determinism & Recoverable Tool Crash Inside Harness ===")
    reg_a = solution.ToolRegistry()
    reg_a.register("write_patch", lambda _: "ok")
    reg_a.register("read_file", lambda _: (_ for _ in ()).throw(PermissionError("denied")))
    reg_b = solution.ToolRegistry()
    reg_b.register("read_file", lambda _: "ok")
    reg_b.register("write_patch", lambda _: "ok")
    assert reg_a.list_names() == reg_b.list_names() == ["read_file", "write_patch"]
    print(f"[FIX] Deterministic sorted tool names protect Prefix Cache: {reg_a.list_names()}")

    turn = {"n": 0}

    def recovering_llm(msgs, _tools):
        turn["n"] += 1
        if turn["n"] == 1:
            return solution.LLMTurn(tool_calls=[{"id": "t1", "name": "read_file", "args": {}}], prompt_tokens=50)
        assert "PermissionError" in msgs[-1]["content"]
        return solution.LLMTurn(content="Reported permission denial cleanly.", prompt_tokens=80)

    harness = solution.MinimalAgentHarness(recovering_llm, reg_a)
    res = harness.run("read secret")
    assert res.final_state == solution.HarnessState.COMPLETED
    print(f"[FIX] Harness isolated tool PermissionError into observation -> {res.answer}")


if __name__ == "__main__":
    drill_1_runaway_cost_without_budget_guard()
    drill_2_nondeterministic_tools_and_tool_crash()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
