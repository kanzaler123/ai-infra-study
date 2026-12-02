"""Stage 5 Fault-Injection Drills (`coding-resume-mock`).

Demonstrates 3 high-frequency interview failure modes against `solution.py`:
  1. Naive `exp(x)` softmax crashes with OverflowError on large logits [1000.0, 1001.0].
  2. Holding `asyncio.Semaphore` OUTSIDE backoff sleep stalls healthy concurrent tasks.
  3. Wall-clock backwards jump breaks naive token-bucket math (negative tokens!).
"""

from __future__ import annotations

import asyncio
import math
from solution import TokenBucketLimiter, online_softmax_1d, run_bounded_retries


def drill_1_naive_softmax_overflow() -> None:
    xs = [1000.0, 1001.0, 999.0]
    overflowed = False
    try:
        _ = [math.exp(x) for x in xs]
    except OverflowError:
        overflowed = True
    assert overflowed
    stable = online_softmax_1d(xs)
    assert abs(sum(stable) - 1.0) < 1e-9
    print(f"[BUG 1 REPRODUCED] Naive exp(1000) raised OverflowError; online_softmax_1d={ [round(p, 4) for p in stable] }")


def drill_2_semaphore_held_during_backoff_stalls_healthy_tasks() -> None:
    async def run() -> None:
        sem = asyncio.Semaphore(1)
        buggy_order: list[str] = []
        calls = 0

        async def buggy_t0():
            nonlocal calls
            async with sem:  # BUG: Semaphore held across retry backoff sleep!
                for attempt in range(2):
                    calls += 1
                    if attempt == 0:
                        buggy_order.append("t0_fail")
                        await asyncio.sleep(0.04)  # Hogging the only slot!
                    else:
                        buggy_order.append("t0_ok")
                        return

        async def buggy_t1():
            async with sem:
                buggy_order.append("t1_ok")

        await asyncio.gather(buggy_t0(), buggy_t1())
        assert buggy_order == ["t0_fail", "t0_ok", "t1_ok"]  # t1 starved until t0 finished backoff!

        # Contrast with solution.run_bounded_retries: t1 runs during t0's backoff!
        good_order: list[str] = []
        g_calls = 0

        async def good_t0():
            nonlocal g_calls
            g_calls += 1
            if g_calls == 1:
                good_order.append("t0_fail")
                raise RuntimeError("transient")
            good_order.append("t0_ok")
            return "A"

        async def good_t1():
            good_order.append("t1_ok")
            return "B"

        await run_bounded_retries([good_t0, good_t1], max_concurrency=1, timeout_s=0.2, max_retries=1, base_backoff_s=0.04)
        assert good_order == ["t0_fail", "t1_ok", "t0_ok"]
        print(
            f"[BUG 2 REPRODUCED] Sem-outside-retry starved healthy task ({buggy_order}) "
            f"vs Sem-inside-retry ({good_order})"
        )

    asyncio.run(run())


def drill_3_wall_clock_rollback_poisoning() -> None:
    # Buggy bucket without max(0.0, dt) lets NTP wall-clock rollback drain tokens negative!
    tokens = 2.0
    dt_bug = 95.0 - 100.0  # NTP stepped clock back by 5s
    tokens_buggy = min(2.0, tokens + dt_bug * 5.0)
    assert tokens_buggy < 0.0

    now = [100.0]
    safe = TokenBucketLimiter(rate_per_sec=5.0, capacity=2.0, clock=lambda: now[0])
    now[0] = 95.0
    assert safe.allow(1.0) is True
    print(
        f"[BUG 3 REPRODUCED] Unclamped clock jump drove tokens to {tokens_buggy:.1f} (blackhole outage); "
        f"monotonic-clamped TokenBucket remained healthy"
    )


if __name__ == "__main__":
    drill_1_naive_softmax_overflow()
    drill_2_semaphore_held_during_backoff_stalls_healthy_tasks()
    drill_3_wall_clock_rollback_poisoning()
    print("All 3 Live-Coding fault-injection drills verified.")
