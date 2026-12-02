"""Stage 0C Kata Exercise: Bounded Async Scheduler & Event Loop Lag Probe.

Run tests (starts RED until you implement the TODOs):
    python scripts/run-labs.py --node python-asyncio
Compare with reference solution:
    python scripts/run-labs.py --node python-asyncio --mode solution
Run fault-injection drill:
    python scripts/run-labs.py --node python-asyncio --mode bugs
"""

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

    Requirements:
    1. Validate `max_concurrency >= 1` and `max_retries >= 0` (raise ValueError otherwise).
    2. Limit concurrent in-flight attempts to `max_concurrency` using `asyncio.Semaphore`.
    3. Enforce `timeout_s` per attempt via `asyncio.wait_for(fn(), timeout=timeout_s)`.
    4. Retry up to `max_retries` times on `Exception` (including `TimeoutError`) with
       exponential backoff `backoff_base_s * (2 ** (attempts - 1))` **OUTSIDE** the Semaphore!
    5. NEVER swallow `asyncio.CancelledError` — re-raise it immediately.
    6. Return `list[TaskResult]` in the exact same order as `tasks`.
    """
    # TODO(Kata): Implement bounded semaphore scheduling, per-attempt timeout,
    # exponential backoff outside the semaphore, and transparent cancellation.
    raise NotImplementedError("TODO(Kata): implement run_bounded_tasks()")


async def measure_event_loop_lag(
    coro: Awaitable[Any],
    *,
    probe_interval_s: float = 0.01,
) -> float:
    """Measure the maximum event loop lag (in milliseconds) while `coro` executes.

    Hint:
    - Spawn a background probe task that loops until a stop Event is set:
      record `t0 = time.perf_counter()`, `await asyncio.sleep(probe_interval_s)`,
      compute `lag_ms = max(0.0, (time.perf_counter() - t0 - probe_interval_s) * 1000.0)`,
      and track the maximum.
    - Let the probe start ticking before awaiting `coro`, then clean up in `finally`.
    """
    # TODO(Kata): Implement the background Event Loop Lag probe.
    raise NotImplementedError("TODO(Kata): implement measure_event_loop_lag()")
