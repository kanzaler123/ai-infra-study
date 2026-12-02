"""Stage 5 Lab (Solution): High-Frequency AI / Agent Infra Live-Coding Kata Bundle."""

from __future__ import annotations

import asyncio
import math
import time
from collections import OrderedDict
from typing import Awaitable, Callable, Sequence, TypeVar

T = TypeVar("T")


def online_softmax_1d(xs: Sequence[float]) -> list[float]:
    if not xs:
        raise ValueError("Input sequence must be non-empty")
    m = -math.inf
    d = 0.0
    for x in xs:
        m_new = x if x > m else m
        d = d * math.exp(m - m_new) + math.exp(x - m_new)
        m = m_new
    return [math.exp(x - m) / d for x in xs]


def online_softmax_2d(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    if not matrix:
        raise ValueError("Matrix must be non-empty")
    return [online_softmax_1d(row) for row in matrix]


class LRUPrefixBlockCache:
    """O(1) OrderedDict-backed LRU cache for chained prefix token blocks."""

    def __init__(self, capacity_blocks: int, block_size: int = 4) -> None:
        if capacity_blocks <= 0 or block_size <= 0:
            raise ValueError("capacity_blocks and block_size must be positive")
        self.capacity_blocks = capacity_blocks
        self.block_size = block_size
        self._store: OrderedDict[tuple[int, ...], int] = OrderedDict()
        self.evictions = 0

    def _prefix_keys(self, tokens: Sequence[int]) -> list[tuple[int, ...]]:
        n_blocks = len(tokens) // self.block_size
        return [tuple(tokens[: (i + 1) * self.block_size]) for i in range(n_blocks)]

    def match_prefix(self, tokens: Sequence[int]) -> int:
        matched_blocks = 0
        for key in self._prefix_keys(tokens):
            if key not in self._store:
                break
            self._store.move_to_end(key)
            matched_blocks += 1
        return matched_blocks * self.block_size

    def put_prefix(self, tokens: Sequence[int]) -> int:
        evicted_here = 0
        for key in self._prefix_keys(tokens):
            if key in self._store:
                self._store.move_to_end(key)
                continue
            if len(self._store) >= self.capacity_blocks:
                self._store.popitem(last=False)
                self.evictions += 1
                evicted_here += 1
            self._store[key] = 1
        return evicted_here


class TokenBucketLimiter:
    """Deterministic Token-Bucket rate limiter using an injectable monotonic clock."""

    def __init__(
        self,
        rate_per_sec: float,
        capacity: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if rate_per_sec <= 0 or capacity <= 0:
            raise ValueError("rate_per_sec and capacity must be positive")
        self.rate_per_sec = rate_per_sec
        self.capacity = capacity
        self._clock = clock
        self._tokens = float(capacity)
        self._last_ts = self._clock()

    def allow(self, cost: float = 1.0) -> bool:
        if cost < 0:
            raise ValueError("cost must be non-negative")
        now = self._clock()
        if now > self._last_ts:
            dt = now - self._last_ts
            self._tokens = min(self.capacity, self._tokens + dt * self.rate_per_sec)
            self._last_ts = now
        if self._tokens >= cost:
            self._tokens -= cost
            return True
        return False


async def run_bounded_retries(
    task_factories: Sequence[Callable[[], Awaitable[T]]],
    max_concurrency: int,
    timeout_s: float,
    max_retries: int = 2,
    base_backoff_s: float = 0.01,
) -> list[T]:
    if max_concurrency < 1 or timeout_s <= 0 or max_retries < 0:
        raise ValueError("Invalid concurrency, timeout, or retries")
    sem = asyncio.Semaphore(max_concurrency)

    async def _run_one(factory: Callable[[], Awaitable[T]]) -> T:
        for attempt in range(max_retries + 1):
            try:
                async with sem:
                    return await asyncio.wait_for(factory(), timeout=timeout_s)
            except asyncio.CancelledError:
                raise
            except Exception:
                if attempt == max_retries:
                    raise
                await asyncio.sleep(base_backoff_s * (2**attempt))
        raise AssertionError("Unreachable")

    return list(await asyncio.gather(*(_run_one(fn) for fn in task_factories)))
