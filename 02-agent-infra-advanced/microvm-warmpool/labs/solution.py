"""Stage 2 Lab Reference Solution: Pre-Warmed MicroVM/Sandbox Pool Manager & Cold-vs-Warm P95 Simulation."""

from __future__ import annotations

import asyncio
import math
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
    """Compute nearest-rank percentile p in [0, 100] (returns 0.0 for empty input)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return round(float(ordered[idx]), 2)


def estimate_pool_size(arrival_rate_rps: float, boot_time_s: float, burst_buffer: int = 2) -> int:
    """Estimate warm pool watermark using Little's Law: ceil(lambda * T_boot) + burst_buffer."""
    return math.ceil(max(0.0, arrival_rate_rps) * max(0.0, boot_time_s)) + max(0, burst_buffer)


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

    async def _boot_into_pool(self) -> None:
        async with self._boot_sem:
            if self._closed or self._ready.full():
                return
            inst = await self.backend.boot()
            inst.from_warm_pool = True
            if self._closed:
                await self.backend.destroy(inst)
                return
            try:
                self._ready.put_nowait(inst)
            except asyncio.QueueFull:
                await self.backend.destroy(inst)

    async def _replenish_loop(self) -> None:
        while not self._closed:
            deficit = self.target_size - self._ready.qsize()
            if deficit > 0:
                await asyncio.gather(*(self._boot_into_pool() for _ in range(deficit)))
            self._replenish_event.clear()
            try:
                await asyncio.wait_for(self._replenish_event.wait(), timeout=0.05)
            except TimeoutError:
                pass

    async def start(self) -> None:
        await asyncio.gather(*(self._boot_into_pool() for _ in range(self.target_size)))
        self._replenisher = asyncio.create_task(self._replenish_loop())

    async def acquire(self) -> SandboxInstance:
        while True:
            try:
                inst = self._ready.get_nowait()
                self._replenish_event.set()
                if time.monotonic() - inst.created_at > self.max_idle_age_s:
                    await self.backend.destroy(inst)
                    continue
                self.pool_hits += 1
                return inst
            except asyncio.QueueEmpty:
                self.cold_fallbacks += 1
                self._replenish_event.set()
                async with self._boot_sem:
                    inst = await self.backend.boot()
                    inst.from_warm_pool = False
                    return inst

    async def release(self, inst: SandboxInstance) -> None:
        """Security invariant: tainted sandboxes are NEVER returned to the pool; always destroy."""
        inst.tainted = True
        await self.backend.destroy(inst)

    async def close(self) -> None:
        self._closed = True
        self._replenish_event.set()
        if self._replenisher is not None:
            self._replenisher.cancel()
            await asyncio.gather(self._replenisher, return_exceptions=True)
            self._replenisher = None
        while not self._ready.empty():
            inst = self._ready.get_nowait()
            await self.backend.destroy(inst)


async def run_latency_comparison(
    n_requests: int = 10,
    *,
    target_size: int = 6,
    boot_latency_s: float = 0.025,
) -> dict[str, Any]:
    """Compare on-demand cold boot P95 latency against WarmPool acquire P95 latency."""
    cold_backend = SimulatedVMBackend(boot_latency_s=boot_latency_s, destroy_latency_s=0.001)
    cold_ms: list[float] = []
    for _ in range(n_requests):
        t0 = time.perf_counter()
        inst = await cold_backend.boot()
        cold_ms.append((time.perf_counter() - t0) * 1000.0)
        await cold_backend.destroy(inst)

    warm_backend = SimulatedVMBackend(boot_latency_s=boot_latency_s, destroy_latency_s=0.001)
    pool = WarmPool(warm_backend, target_size=target_size, max_boot_concurrency=target_size)
    await pool.start()
    warm_ms: list[float] = []
    try:
        for _ in range(n_requests):
            t0 = time.perf_counter()
            inst = await pool.acquire()
            warm_ms.append((time.perf_counter() - t0) * 1000.0)
            await pool.release(inst)
            await asyncio.sleep(boot_latency_s * 0.4)
    finally:
        hits = pool.pool_hits
        fallbacks = pool.cold_fallbacks
        await pool.close()

    cold_p95 = percentile(cold_ms, 95)
    warm_p95 = percentile(warm_ms, 95)
    speedup = round(cold_p95 / max(warm_p95, 0.05), 2)
    return {
        "cold_p95_ms": cold_p95,
        "warm_p95_ms": warm_p95,
        "pool_hits": hits,
        "cold_fallbacks": fallbacks,
        "speedup": speedup,
    }
