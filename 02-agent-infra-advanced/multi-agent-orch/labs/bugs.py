"""Production Fault Drills for multi-agent-orch.

Run with:
    python scripts/run-labs.py --node multi-agent-orch --mode bugs
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


async def drill_1_gather_fail_fast_vs_partial_resilience() -> None:
    print("=== Drill 1: Bare asyncio.gather Wiping Out Healthy Siblings vs Isolated Fan-In ===")

    async def worker(brief: solution.TaskBrief, _ctx: list[str]) -> tuple[str, int]:
        await asyncio.sleep(0.01)
        if brief.subtask_id == "bad":
            raise RuntimeError("Upstream 429 rate limit")
        return f"valuable-work-{brief.subtask_id}", 150

    briefs = [solution.TaskBrief(f"good-{i}", f"Analyze {i}") for i in range(4)] + [
        solution.TaskBrief("bad", "Flaky endpoint")
    ]
    try:
        await asyncio.gather(*(worker(b, []) for b in briefs))
    except RuntimeError as exc:
        print(f"[BUG] Bare asyncio.gather crashed on 1 branch ({exc}), discarding all 4 completed branches!")

    orch = solution.SupervisorOrchestrator(worker, max_concurrency=2, token_budget=2000, min_quorum=0.6)
    rep = await orch.run(briefs)
    assert rep.status == "COMPLETED" and rep.degraded and len(rep.succeeded) == 4
    print(f"[FIX] SupervisorOrchestrator preserved {len(rep.succeeded)}/5 branches (peak_conc={rep.max_observed_concurrency}, status={rep.status}).\n")


async def drill_2_hung_worker_and_budget_guard() -> None:
    print("=== Drill 2: Hung Worker Tail-Latency Isolation & Shared Token Cap ===")

    async def mixed(brief: solution.TaskBrief, _ctx: list[str]) -> tuple[str, int]:
        if brief.subtask_id == "hung":
            await asyncio.sleep(5.0)
        await asyncio.sleep(0.01)
        return "ok", 300

    briefs = [
        solution.TaskBrief("a", "fast A", timeout_s=0.3),
        solution.TaskBrief("b", "fast B", timeout_s=0.3),
        solution.TaskBrief("hung", "stalled branch", timeout_s=0.05),
    ]
    orch = solution.SupervisorOrchestrator(mixed, max_concurrency=3, token_budget=700, min_quorum=0.6)
    rep = await orch.run(briefs)
    assert rep.status == "COMPLETED" and len(rep.succeeded) == 2 and rep.failed[0].subtask_id == "hung"
    print(f"[FIX] Hung branch isolated in {rep.failed[0].elapsed_ms}ms ({rep.failed[0].error}); total_tokens={rep.total_tokens} <= 700.")


if __name__ == "__main__":
    asyncio.run(drill_1_gather_fail_fast_vs_partial_resilience())
    asyncio.run(drill_2_hung_worker_and_budget_guard())
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
