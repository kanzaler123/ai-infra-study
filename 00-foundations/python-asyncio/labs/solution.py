"""Stage 0C Reference Solution: Bounded Async Scheduler & Event Loop Lag Probe."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable


@dataclass
class TaskResult:
    task_id: str
    ok: bool
    value: Any = None
    error: str | None = None
    attempts: int = 0


async def run_bounded_tasks(
    tasks: list[tuple[str, Callable[[], Awaitable[Any]]]],
    *,
    max_concurrency: int = 8,
    timeout_s: float = 0.2,
    max_retries: int = 2,
    backoff_base_s: float = 0.01,
) -> list[TaskResult]:
    """Execute async jobs with semaphore backpressure, per-attempt timeout & retries.

    Key engineering invariants:
    1. Acquire Semaphore only around the actual attempt (NOT around backoff sleep!).
    2. Enforce `timeout_s` per attempt inside the Semaphore.
    3. Never swallow `asyncio.CancelledError`; let cancellation propagate immediately.
    4. Preserve input task ordering in the returned list.
    """
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be >= 1")
    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")

    sem = asyncio.Semaphore(max_concurrency)

    async def _worker(task_id: str, fn: Callable[[], Awaitable[Any]]) -> TaskResult:
        attempts = 0
        last_err = ""
        while attempts <= max_retries:
            attempts += 1
            try:
                async with sem:
                    val = await asyncio.wait_for(fn(), timeout=timeout_s)
                    return TaskResult(task_id=task_id, ok=True, value=val, attempts=attempts)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                if attempts <= max_retries:
                    # Backoff MUST happen outside `async with sem:` so idle retry waits
                    # do not starve healthy tasks waiting for concurrency slots.
                    await asyncio.sleep(backoff_base_s * (2 ** (attempts - 1)))
        return TaskResult(task_id=task_id, ok=False, error=last_err, attempts=attempts)

    coros = [_worker(tid, fn) for tid, fn in tasks]
    return list(await asyncio.gather(*coros))


async def measure_event_loop_lag(
    coro: Awaitable[Any],
    *,
    probe_interval_s: float = 0.01,
) -> float:
    """Measure the maximum event loop lag (in milliseconds) while `coro` executes.

    A background probe repeatedly sleeps for `probe_interval_s` and computes:
        lag_ms = max(0.0, (actual_elapsed - probe_interval_s) * 1000.0)
    Blocking the main thread (e.g. `time.sleep`) stalls the probe and spikes lag_ms.
    """
    if probe_interval_s <= 0:
        raise ValueError("probe_interval_s must be > 0")

    max_lag_ms = 0.0
    stop = asyncio.Event()
    started = asyncio.Event()

    async def _probe() -> None:
        nonlocal max_lag_ms
        started.set()
        while not stop.is_set():
            t0 = time.perf_counter()
            await asyncio.sleep(probe_interval_s)
            lag_ms = max(0.0, (time.perf_counter() - t0 - probe_interval_s) * 1000.0)
            if lag_ms > max_lag_ms:
                max_lag_ms = lag_ms

    probe_task = asyncio.create_task(_probe())
    try:
        await started.wait()
        await asyncio.sleep(probe_interval_s)  # Let probe arm at least one timer tick
        await coro
    finally:
        stop.set()
        await probe_task

    return max_lag_ms
