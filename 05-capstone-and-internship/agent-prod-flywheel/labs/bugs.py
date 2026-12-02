"""Fault-Injection Drill for `agent-prod-flywheel`.

Demonstrates two real production Agent Operations failure modes:
  1. Non-sticky per-request random canary splits a single multi-turn conversation across
     incompatible bundles (destroying Prefix KV Cache hit rate & tool format consistency)
     vs `StickyCanaryRouter` deterministic session stickiness.
  2. Runaway retry loop burning an unbounded LLM bill without a budget circuit breaker
     vs `TenantBudgetCircuitBreaker` degrading at 80% and tripping cleanly at 100%.

Run directly:
    python scripts/run-labs.py --node agent-prod-flywheel --mode bugs
"""

from __future__ import annotations

import random
from solution import StickyCanaryRouter, TenantBudgetCircuitBreaker


def drill_nonsticky_canary_cache_thrash() -> None:
    print("=== [Bug 1] Non-Sticky Random Canary Splits Multi-Turn Session & Thrashes Prefix KV Cache ===")
    rng = random.Random(7)
    turns = 10
    # BUGGY: coin-flip per turn at 30% canary -> switches bundle mid-conversation!
    random_route = ["canary" if rng.random() < 0.30 else "baseline" for _ in range(turns)]
    switches_buggy = sum(1 for a, b in zip(random_route, random_route[1:]) if a != b)
    print(f"  BUGGY random per-turn route : {random_route}")
    print(f"    -> {switches_buggy} mid-session bundle switches (prefix KV cache invalidated every switch!)")
    assert switches_buggy >= 2

    # FIXED: StickyCanaryRouter hashes session_id deterministically
    router = StickyCanaryRouter("bundle-v1", "bundle-v2", canary_bps=3000, salt="prod-rel-9")
    sticky_route = [router.route("sess-enterprise-77")["variant"] for _ in range(turns)]
    switches_fixed = sum(1 for a, b in zip(sticky_route, sticky_route[1:]) if a != b)
    print(f"  FIXED StickyCanaryRouter    : {sticky_route} ({switches_fixed} switches -> 100% cache affinity!)\n")
    assert switches_fixed == 0


def drill_runaway_agent_bill_shock() -> None:
    print("=== [Bug 2] Runaway Retry Loop Unbounded Bill Shock vs 3-Tier `TenantBudgetCircuitBreaker` ===")
    pricing = {
        "flagship": {"input": 3.0, "cached_input": 0.3, "output": 15.0},
        "economy": {"input": 0.25, "cached_input": 0.05, "output": 1.0},
    }
    # BUGGY: runaway loop runs 50 flagship calls (500K uncached in + 50K out each -> $2.25/call)
    unbounded_spend = 50 * ((500_000 * 3.0 + 50_000 * 15.0) / 1_000_000.0)
    print(f"  BUGGY unguarded runaway loop (50 retries): burned ${unbounded_spend:.2f} on a $10.00 tenant budget!")
    assert unbounded_spend > 100.0

    # FIXED: TenantBudgetCircuitBreaker downgrades at 80% and trips hard at 100%
    breaker = TenantBudgetCircuitBreaker(pricing_per_1m=pricing, downgrade_threshold=0.80)
    breaker.set_tenant_budget("startup-tenant", limit_usd=10.0)
    calls_executed = 0
    saw_degraded = False
    for _ in range(50):
        st = breaker.check_status("startup-tenant")
        if not st["allow_request"]:
            break
        model = "economy" if st["recommended_tier"] == "economy" else "flagship"
        if st["state"] == "degraded":
            saw_degraded = True
        breaker.record_usage("startup-tenant", model, input_tokens=500_000, cached_input_tokens=0, output_tokens=50_000)
        calls_executed += 1

    final_st = breaker.check_status("startup-tenant")
    print(
        f"  FIXED TenantBudgetCircuitBreaker: stopped after {calls_executed} calls | "
        f"saw_degraded={saw_degraded} | final_spend=${final_st['spend_usd']:.2f} | state={final_st['state']}\n"
    )
    assert saw_degraded and final_st["state"] == "tripped" and final_st["spend_usd"] < 12.0


if __name__ == "__main__":
    drill_nonsticky_canary_cache_thrash()
    drill_runaway_agent_bill_shock()
    print("All agent-prod-flywheel fault-injection drills observed and verified.")
