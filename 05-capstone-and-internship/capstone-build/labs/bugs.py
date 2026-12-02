"""Stage 5 Fault-Injection Drills (`capstone-build`).

Demonstrates 3 real cross-layer Agentic Serving bugs against `solution.py`:
  1. Unsorted tool schema dict busts prefix hash across identical tool sets.
  2. Naive prefix-only routing (beta=0) pins 100% hotspot traffic onto w0 while w1 sits idle.
  3. Missing `finally` cleanup leaks active_load slots on schema/backend errors until cluster deadlocks.
"""

from __future__ import annotations

import hashlib
import json
from solution import PrefixAwareRouter, WorkerState, compile_stable_prefix


def drill_1_unsorted_tools_hash_drift() -> None:
    t1 = {"read": "r", "bash": "b"}
    t2 = {"bash": "b", "read": "r"}
    bad1 = hashlib.sha256(json.dumps(t1).encode()).hexdigest()[:16]
    bad2 = hashlib.sha256(json.dumps(t2).encode()).hexdigest()[:16]
    _, good1 = compile_stable_prefix("SYS", t1)
    _, good2 = compile_stable_prefix("SYS", t2)
    assert bad1 != bad2 and good1 == good2
    print(f"[BUG 1 REPRODUCED] Unsorted tools drifted hash ({bad1} != {bad2}); sorted stayed identical ({good1})")


def drill_2_hotspot_collapse_without_bounded_load() -> None:
    w0 = WorkerState("w0", capacity=4, active_load=3, cached_prefixes={"hot"})
    w1 = WorkerState("w1", capacity=4, active_load=0, cached_prefixes=set())
    naive_router = PrefixAwareRouter([w0, w1], alpha=1.0, beta=0.0)  # ignores load!
    bounded_router = PrefixAwareRouter([w0, w1], alpha=1.0, beta=1.5)
    naive_w, _ = naive_router.route("hot")
    bounded_w, _ = bounded_router.route("hot")
    assert naive_w.worker_id == "w0" and bounded_w.worker_id == "w1"
    print(
        f"[BUG 2 REPRODUCED] Pure affinity router (beta=0) overloaded {naive_w.worker_id} (3/4 -> 4/4); "
        f"bounded-load router spilled to idle {bounded_w.worker_id} (0/4)"
    )


def drill_3_missing_finally_slot_leak() -> None:
    w = WorkerState("w0", capacity=1)
    # Buggy handler increments active_load without try/finally
    w.active_load += 1
    try:
        raise ValueError("malformed_json")
    except ValueError:
        pass  # forgot to decrement w.active_load!
    router = PrefixAwareRouter([w])
    chosen, _ = router.route("any")
    assert chosen is None
    print("[BUG 3 REPRODUCED] Missing `finally` leaked worker slot (active_load=1/1 -> permanent REJECTED_OVERLOAD)")


if __name__ == "__main__":
    drill_1_unsorted_tools_hash_drift()
    drill_2_hotspot_collapse_without_bounded_load()
    drill_3_missing_finally_slot_leak()
    print("All 3 Capstone Serving Pipeline fault-injection drills verified.")
