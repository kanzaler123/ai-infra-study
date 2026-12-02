"""Production Fault Drills for trajectory-replay.

Run with:
    python scripts/run-labs.py --node trajectory-replay --mode bugs
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_volatile_metadata_false_miss() -> None:
    print("=== Drill 1: Volatile request_id/timestamp Breaking Naive Replay vs Canonical Hash ===")
    a1 = {"query": "oom_bug", "request_id": "req-001", "timestamp": 1700000001}
    a2 = {"query": "oom_bug", "request_id": "req-999", "timestamp": 1700009999}
    assert a1 != a2
    print("[BUG] Naive dict equality treated identical tool calls with new request_id/timestamp as a MISS!")

    rec = solution.TrajectoryRecorder("run-vol", {"search": lambda a: [f"doc:{a['query']}"]})
    rec.call(1, "search", a1)
    engine = solution.MockReplayEngine(rec.cassette)
    hit = engine.replay_call(1, "search", a2)
    assert hit.result == ["doc:oom_bug"]
    print(f"[FIX] Canonical hash matched offline replay with 0 live calls -> {hit.result}\n")


def drill_2_refactor_drift_detection_and_pareto_taxonomy() -> None:
    print("=== Drill 2: Silent Refactor Drift Caught Offline & Failure Taxonomy Pareto ===")
    live_calls = 0

    def dangerous_refund(a):
        nonlocal live_calls
        live_calls += 1
        return {"refunded": a["amount"]}

    rec = solution.TrajectoryRecorder("run-prod-77", {"issue_refund": dangerous_refund})
    rec.call(1, "issue_refund", {"amount": 50})
    rec.cassette.failure_tag = "compaction_constraint_loss"

    engine = solution.MockReplayEngine(rec.cassette)
    try:
        # Simulated buggy refactor accidentally doubled refund amount from 50 to 100!
        engine.replay_call(1, "issue_refund", {"amount": 100})
        raise AssertionError("Should have raised ARGS_DRIFT")
    except solution.CassetteDriftError as exc:
        assert exc.drift_kind == "ARGS_DRIFT" and live_calls == 1
        print(f"[FIX] Offline replay caught refactored amount bug before prod (live_calls={live_calls}): {exc}")

    pareto = solution.summarize_failure_taxonomy(
        [
            rec.cassette,
            solution.TrajectoryCassette("r2", failure_tag="retrieval_miss"),
            solution.TrajectoryCassette("r3", failure_tag="retrieval_miss"),
        ]
    )
    assert pareto[0] == ("retrieval_miss", 2)
    print(f"[FIX] Failure Taxonomy Pareto prioritizes top infra root cause first: {pareto}")


if __name__ == "__main__":
    drill_1_volatile_metadata_false_miss()
    drill_2_refactor_drift_detection_and_pareto_taxonomy()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
