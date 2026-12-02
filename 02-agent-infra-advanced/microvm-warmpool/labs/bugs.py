"""Production Fault Drills for microvm-warmpool.

Run with:
    python scripts/run-labs.py --node microvm-warmpool --mode bugs
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


async def drill_1_dirty_sandbox_reuse_vs_destroy_on_release() -> None:
    print("=== Drill 1: Cross-Tenant Leak via Dirty Sandbox Reuse vs Destroy-on-Release ===")
    # Naive pool bug: pushing a used sandbox back into the ready queue lets tenant B read tenant A's files!
    naive_pool_mem: list[dict[str, str]] = [{"id": "sbx-1", "tmp_secret": ""}]
    vm_a = naive_pool_mem.pop()
    vm_a["tmp_secret"] = "TENANT_A_JWT_SECRET"
    naive_pool_mem.append(vm_a)  # BUG: reused without destroy!
    vm_b = naive_pool_mem.pop()
    assert vm_b["tmp_secret"] == "TENANT_A_JWT_SECRET"
    print(f"[BUG] Reused sandbox leaked Tenant A data to Tenant B: {vm_b['tmp_secret']}")

    backend = solution.SimulatedVMBackend(boot_latency_s=0.01, destroy_latency_s=0.001)
    pool = solution.WarmPool(backend, target_size=2)
    await pool.start()
    inst_a = await pool.acquire()
    await pool.release(inst_a)
    inst_b = await pool.acquire()
    assert inst_a.destroyed and inst_a.tainted and inst_b.sandbox_id != inst_a.sandbox_id
    await pool.release(inst_b)
    await pool.close()
    print(f"[FIX] WarmPool destroyed {inst_a.sandbox_id} on release and issued clean {inst_b.sandbox_id}.\n")


async def drill_2_cold_tail_latency_and_burst_degradation() -> None:
    print("=== Drill 2: Cold-Start P95 Tail Latency vs WarmPool & Burst Fallback ===")
    comp = await solution.run_latency_comparison(n_requests=8, target_size=6, boot_latency_s=0.03)
    assert comp["warm_p95_ms"] < comp["cold_p95_ms"] * 0.5
    print(
        f"[FIX] Cold P95={comp['cold_p95_ms']}ms -> Warm P95={comp['warm_p95_ms']}ms "
        f"(speedup={comp['speedup']}x, hits={comp['pool_hits']}, fallbacks={comp['cold_fallbacks']})"
    )


if __name__ == "__main__":
    asyncio.run(drill_1_dirty_sandbox_reuse_vs_destroy_on_release())
    asyncio.run(drill_2_cold_tail_latency_and_burst_degradation())
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
