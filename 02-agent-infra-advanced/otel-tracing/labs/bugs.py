"""Production Fault Drills for otel-tracing.

Run with:
    python scripts/run-labs.py --node otel-tracing --mode bugs
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


async def drill_1_global_span_cross_contamination() -> None:
    print("=== Drill 1: Global active_span Corruption Under Asyncio vs ContextVars ===")
    naive_global = {"parent": None}
    naive_links: dict[str, str | None] = {}

    async def buggy_worker(name: str, delay: float) -> None:
        naive_global["parent"] = f"worker.{name}"
        await asyncio.sleep(delay)
        naive_links[f"tool.{name}"] = naive_global["parent"]

    await asyncio.gather(buggy_worker("A", 0.03), buggy_worker("B", 0.01))
    assert naive_links["tool.A"] == "worker.B"
    print(f"[BUG] Global span variable corrupted parent tree: tool.A attached to {naive_links['tool.A']}!")

    tracer = solution.GenAITracer()

    async def clean_worker(name: str, delay: float) -> None:
        with tracer.span(f"worker.{name}"):
            await asyncio.sleep(delay)
            with tracer.span(f"tool.{name}"):
                pass

    with tracer.span("root"):
        await asyncio.gather(clean_worker("A", 0.03), clean_worker("B", 0.01))
    by_name = {s.name: s for s in tracer.spans}
    assert by_name["tool.A"].parent_span_id == by_name["worker.A"].span_id
    assert by_name["tool.B"].parent_span_id == by_name["worker.B"].span_id
    print("[FIX] ContextVars-isolated GenAITracer kept worker.A -> tool.A and worker.B -> tool.B strictly separate.\n")


def drill_2_silent_prefix_cache_regression() -> None:
    print("=== Drill 2: Silent Prefix Cache Regression Exposed by GenAI Cost Accounting ===")
    healthy = [
        solution.SpanRecord("t1", "s1", None, "llm.chat", 0, 120, attributes={
            "gen_ai.usage.input_tokens": 10_000,
            "gen_ai.usage.cache_read.input_tokens": 8_500,
            "gen_ai.usage.output_tokens": 200,
        })
    ]
    regressed = [
        solution.SpanRecord("t2", "s2", None, "llm.chat", 0, 820, attributes={
            "gen_ai.usage.input_tokens": 10_000,
            "gen_ai.usage.cache_read.input_tokens": 0,
            "gen_ai.usage.output_tokens": 200,
        })
    ]
    c_ok = solution.compute_llm_cost_summary(healthy)
    c_bad = solution.compute_llm_cost_summary(regressed)
    assert c_bad["total_cost_usd"] > c_ok["total_cost_usd"] * 3
    print(f"[BUG] Cache-broken trace (HTTP 200 OK!) hit_rate={c_bad['cache_hit_rate']:.0%}, cost=${c_bad['total_cost_usd']:.5f}")
    print(f"[FIX] Healthy cached trace hit_rate={c_ok['cache_hit_rate']:.0%}, cost=${c_ok['total_cost_usd']:.5f} (>3x cheaper!)")


if __name__ == "__main__":
    asyncio.run(drill_1_global_span_cross_contamination())
    drill_2_silent_prefix_cache_regression()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
