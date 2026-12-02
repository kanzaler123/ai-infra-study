"""Stage 2 Kata Exercise: Pre-Warmed MicroVM/Sandbox Pool Manager & Cold-vs-Warm P95 Simulation.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node microvm-warmpool
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Sequence


@dataclass
class SandboxInstance:
    sandbox_id: str
    created_at: float
    from_warm_pool: bool = False
    destroyed: bool = False
    tainted: bool = False


class SimulatedVMBackend:
    """Fast deterministic async MicroVM backend simulating boot and teardown latency."""

    def __init__(self, *, boot_latency_s: float = 0.025, destroy_latency_s: float = 0.002) -> None:
        self.boot_latency_s = boot_latency_s
        self.destroy_latency_s = destroy_latency_s
        self._seq = 0
        self.boot_count = 0
        self.destroy_count = 0
        self.destroyed_ids: list[str] = []

    async def boot(self) -> SandboxInstance:
        await asyncio.sleep(self.boot_latency_s)
        self._seq += 1
        self.boot_count += 1
        return SandboxInstance(sandbox_id=f"vm-{self._seq:04d}", created_at=time.monotonic())

    async def destroy(self, inst: SandboxInstance) -> None:
        await asyncio.sleep(self.destroy_latency_s)
        inst.destroyed = True
        self.destroy_count += 1
        self.destroyed_ids.append(inst.sandbox_id)


def percentile(values: Sequence[float], p: float) -> float:
    """Compute nearest-rank percentile p in [0, 100], rounded to 2 decimals (0.0 for empty input)."""
    # TODO(Kata): Implement nearest-rank percentile computation.
    raise NotImplementedError("TODO(Kata): implement percentile")


def estimate_pool_size(arrival_rate_rps: float, boot_time_s: float, burst_buffer: int = 2) -> int:
    """Estimate warm pool target watermark using Little's Law: ceil(arrival_rate_rps * boot_time_s) + burst_buffer."""
    # TODO(Kata): Implement Little's Law warm pool sizing formula.
    raise NotImplementedError("TODO(Kata): implement estimate_pool_size")


class WarmPool:
    """Pre-warmed sandbox pool with async replenishment, burst fallback, and destroy-on-release isolation."""

    def __init__(
        self,
        backend: SimulatedVMBackend,
        *,
        target_size: int = 4,
        max_boot_concurrency: int = 4,
        max_idle_age_s: float = 60.0,
    ) -> None:
        self.backend = backend
        self.target_size = target_size
        self.max_idle_age_s = max_idle_age_s
        self._ready: asyncio.Queue[SandboxInstance] = asyncio.Queue(maxsize=target_size)
        self._boot_sem = asyncio.Semaphore(max_boot_concurrency)
        self._replenish_event = asyncio.Event()
        self._closed = False
        self._replenisher: asyncio.Task[None] | None = None
        self.pool_hits = 0
        self.cold_fallbacks = 0

    @property
    def ready_count(self) -> int:
        return self._ready.qsize()

    async def start(self) -> None:
        """Pre-warm target_size instances into self._ready and start background async replenisher."""
        # TODO(Kata): Boot initial warm instances and start background replenish loop.
        raise NotImplementedError("TODO(Kata): implement WarmPool.start")

    async def acquire(self) -> SandboxInstance:
        """Pop a fresh ready instance in O(1) (discarding stale instances older than max_idle_age_s),
        wake the replenisher, and increment pool_hits; if empty, fall back to backend.boot()
        under self._boot_sem and increment cold_fallbacks.
        """
        # TODO(Kata): Implement O(1) warm acquire with stale eviction and graceful cold fallback.
        raise NotImplementedError("TODO(Kata): implement WarmPool.acquire")

    async def release(self, inst: SandboxInstance) -> None:
        """Security invariant: mark inst.tainted=True and destroy it via backend.destroy(inst); NEVER reuse."""
        # TODO(Kata): Implement destroy-on-release isolation.
        raise NotImplementedError("TODO(Kata): implement WarmPool.release")

    async def close(self) -> None:
        """Stop background replenisher and destroy all remaining idle instances in self._ready."""
        # TODO(Kata): Implement graceful pool shutdown and idle VM cleanup.
        raise NotImplementedError("TODO(Kata): implement WarmPool.close")


async def run_latency_comparison(
    n_requests: int = 10,
    *,
    target_size: int = 6,
    boot_latency_s: float = 0.025,
) -> dict[str, Any]:
    """Compare cold on-demand boot P95 latency vs WarmPool acquire P95 latency.

    Return {'cold_p95_ms', 'warm_p95_ms', 'pool_hits', 'cold_fallbacks', 'speedup'}.
    """
    # TODO(Kata): Benchmark cold boots vs WarmPool hits and return P95 comparison summary.
    raise NotImplementedError("TODO(Kata): implement run_latency_comparison")
