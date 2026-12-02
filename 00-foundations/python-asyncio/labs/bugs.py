"""Fault-Injection Drill for `python-asyncio`.

Demonstrates two classic production asyncio bugs and contrasts them with fixed behavior:
  1. Sleeping (retry backoff) INSIDE `asyncio.Semaphore` -> starves concurrency slots.
  2. Swallowing `asyncio.CancelledError` via `except BaseException:` -> leaks zombie work.

Run directly:
    python scripts/run-labs.py --node python-asyncio --mode bugs
"""

from __future__ import annotations

import asyncio
import time


async def drill_backoff_inside_semaphore() -> None:
    print("=== [Bug 1] Retry backoff sleep INSIDE asyncio.Semaphore ===")
    sem_bad = asyncio.Semaphore(1)
    sem_good = asyncio.Semaphore(1)
    order_bad: list[str] = []
    order_good: list[str] = []

    async def worker(name: str, fail_once: bool, sem: asyncio.Semaphore, order: list[str], buggy: bool) -> None:
        failed = False
        if buggy:
            # BUG: wrapping the entire retry loop inside `async with sem:` holds the slot during backoff!
            async with sem:
                while True:
                    if fail_once and not failed:
                        failed = True
                        order.append(f"{name}:fail")
                        await asyncio.sleep(0.12)
                        continue
                    await asyncio.sleep(0.01)
                    order.append(f"{name}:done")
                    return
        else:
            # FIX: acquire the semaphore per attempt and sleep backoff OUTSIDE `async with sem:`!
            while True:
                need_backoff = False
                async with sem:
                    if fail_once and not failed:
                        failed = True
                        order.append(f"{name}:fail")
                        need_backoff = True
                    else:
                        await asyncio.sleep(0.01)
                        order.append(f"{name}:done")
                        return
                if need_backoff:
                    await asyncio.sleep(0.12)

    t0 = time.perf_counter()
    await asyncio.gather(
        worker("flaky", True, sem_bad, order_bad, buggy=True),
        worker("healthy", False, sem_bad, order_bad, buggy=True),
    )
    bad_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    await asyncio.gather(
        worker("flaky", True, sem_good, order_good, buggy=False),
        worker("healthy", False, sem_good, order_good, buggy=False),
    )
    good_ms = (time.perf_counter() - t0) * 1000

    print(f"  BUGGY order={order_bad} ({bad_ms:.1f} ms) <- healthy starved behind flaky's backoff!")
    print(f"  FIXED order={order_good} ({good_ms:.1f} ms) <- healthy ran immediately during backoff!\n")
    assert order_bad == ["flaky:fail", "flaky:done", "healthy:done"]
    assert order_good == ["flaky:fail", "healthy:done", "flaky:done"]


async def drill_swallowing_cancelled_error() -> None:
    print("=== [Bug 2] Swallowing asyncio.CancelledError via bare `except BaseException:` ===")
    leaked_ticks = 0

    async def buggy_task() -> str:
        nonlocal leaked_ticks
        for _ in range(3):
            try:
                await asyncio.sleep(0.05)
            except BaseException:
                # BUG: swallows CancelledError (which inherits from BaseException in Python 3.8+)!
                leaked_ticks += 1
        return "survived_cancel_and_kept_billing_llm!"

    async def clean_task() -> str:
        try:
            await asyncio.sleep(0.5)
            return "unreachable"
        except asyncio.CancelledError:
            # FIX: clean up resources, then ALWAYS re-raise CancelledError.
            raise

    t_bad = asyncio.create_task(buggy_task())
    await asyncio.sleep(0.01)
    t_bad.cancel()
    res_bad = await t_bad
    print(f"  BUGGY task result={res_bad!r} (swallowed cancel {leaked_ticks}x -> zombie token spend!)")
    assert leaked_ticks >= 1

    t_good = asyncio.create_task(clean_task())
    await asyncio.sleep(0.01)
    t_good.cancel()
    cancelled_cleanly = False
    try:
        await t_good
    except asyncio.CancelledError:
        cancelled_cleanly = True
    print(f"  FIXED task cancelled cleanly={cancelled_cleanly} -> immediate resource release!")
    assert cancelled_cleanly


async def main() -> None:
    await drill_backoff_inside_semaphore()
    await drill_swallowing_cancelled_error()
    print("\nAll python-asyncio fault-injection drills observed and verified.")


if __name__ == "__main__":
    asyncio.run(main())
