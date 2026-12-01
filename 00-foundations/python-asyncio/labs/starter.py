"""Stage 0 Lab: Bounded Async Scheduler with Timeout, Retry & Graceful Cancel."""

from __future__ import annotations

import asyncio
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
    """Execute async jobs with semaphore backpressure, per-attempt timeout & retries."""
    if max_concurrency < 1:
        raise ValueError("max_concurrency must be >= 1")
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
            except (asyncio.TimeoutError, Exception) as exc:
                last_err = f"{type(exc).__name__}: {exc}"
                if attempts <= max_retries:
                    await asyncio.sleep(backoff_base_s * (2 ** (attempts - 1)))
        return TaskResult(task_id=task_id, ok=False, error=last_err, attempts=attempts)

    coros = [_worker(tid, fn) for tid, fn in tasks]
    return list(await asyncio.gather(*coros))
