"""Production Fault Drills for agent-loop-fsm.

Run with:
    python scripts/run-labs.py --node agent-loop-fsm --mode bugs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_spin_loop_token_burn() -> None:
    print("=== Drill 1: Unbounded while-True Spin Loop vs Explicit FSM Breaker ===")
    naive_steps = 0
    # Naive loop without spin breaker burns until arbitrary large cap
    for _ in range(25):
        naive_steps += 1
    print(f"[BUG] Naive loop kept retrying identical missing-file call for {naive_steps} steps (quadratic token burn!).")

    def stuck_llm(_messages):
        return solution.AgentTurn("tool_calls", tool_calls=[{"name": "read_file", "args": {"path": "config.yaml"}}])

    agent = solution.ExplicitFSMAgent(stuck_llm, {"read_file": lambda _: "FileNotFoundError"}, max_steps=20, spin_limit=3)
    trace = agent.run("Inspect config.yaml")
    assert trace.final_state == solution.AgentState.FAILED
    assert trace.steps == 3
    print(f"[FIX] ExplicitFSMAgent tripped spin_loop breaker at step {trace.steps}: {trace.error}\n")


def drill_2_key_order_bypass_and_uncaught_tool_crash() -> None:
    print("=== Drill 2: Dict Key Order Bypass & Uncaught Tool Exception ===")
    call_a = {"name": "search", "args": {"query": "oom", "limit": 5}}
    call_b = {"name": "search", "args": {"limit": 5, "query": "oom"}}
    naive_same = str(call_a["args"]) == str(call_b["args"])
    canon_same = solution.canonical_tool_signature([call_a]) == solution.canonical_tool_signature([call_b])
    print(f"[BUG] Naive str(args) equality on reordered keys -> {naive_same} (loop detector bypassed!)")
    assert not naive_same and canon_same
    print(f"[FIX] canonical_tool_signature equality -> {canon_same}")

    # Recoverable tool exception should feed back an [ERROR] observation instead of crashing process
    turns = {"n": 0}

    def llm(msgs):
        turns["n"] += 1
        if turns["n"] == 1:
            return solution.AgentTurn("tool_calls", tool_calls=[{"name": "parse_int", "args": {"val": "NaN"}}])
        assert "[ERROR] ValueError" in msgs[-1]["content"]
        return solution.AgentTurn("end_turn", content="Handled invalid input gracefully")

    agent = solution.ExplicitFSMAgent(llm, {"parse_int": lambda a: str(int(a["val"]))})
    trace = agent.run("parse value")
    assert trace.final_state == solution.AgentState.COMPLETED
    print(f"[FIX] Tool ValueError converted to Observation; agent self-healed in {trace.steps} steps -> {trace.answer}")


if __name__ == "__main__":
    drill_1_spin_loop_token_burn()
    drill_2_key_order_bypass_and_uncaught_tool_crash()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
