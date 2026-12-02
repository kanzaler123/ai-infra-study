"""Stage 5 Lab (Exercise): High-Frequency AI / Agent Infra Live-Coding Kata Bundle.

Four high-frequency interview primitives to implement from scratch:
  1. Online Softmax 1D / 2D (numerically stable running-max streaming pass)
  2. LRU Prefix Block Cache (O(1) OrderedDict prefix block caching & LRU eviction)
  3. Token-Bucket Rate Limiter (monotonic clock refill capped at burst capacity)
  4. Async Bounded Retry Runner (Semaphore INSIDE retry loop + timeout + CancelledError propagation)

Run:
    python scripts/run-labs.py --node coding-resume-mock
"""

from __future__ import annotations

import asyncio
import math
import time
from collections import OrderedDict
from typing import Awaitable, Callable, Sequence, TypeVar

T = TypeVar("T")


def online_softmax_1d(xs: Sequence[float]) -> list[float]:
    """Compute numerically stable Online Softmax over a 1D sequence.

    Requirements:
    - Raise `ValueError` on empty input.
    - First streaming pass computes running `(m, d)`:
        m_new = max(m, x)
        d = d * exp(m - m_new) + exp(x - m_new)
        m = m_new
    - Second pass emits `[exp(x - m) / d for x in xs]`.
    - Must NEVER overflow on large logits such as `[10000.0, 10001.0, 9999.0]`.
    """
    raise NotImplementedError("TODO: implement online_softmax_1d")


def online_softmax_2d(matrix: Sequence[Sequence[float]]) -> list[list[float]]:
    """Apply `online_softmax_1d` independently along each row (last axis) of a 2D matrix."""
    raise NotImplementedError("TODO: implement online_softmax_2d")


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
        """Return cumulative block-aligned prefix keys: `tuple(tokens[:k*block_size])`."""
        n_blocks = len(tokens) // self.block_size
        return [tuple(tokens[: (i + 1) * self.block_size]) for i in range(n_blocks)]

    def match_prefix(self, tokens: Sequence[int]) -> int:
        """Return longest contiguous cached prefix length in tokens, promoting hit blocks to MRU.

        Walk cumulative prefix keys from block 1 upward; stop at the first miss.
        For every hit key, call `self._store.move_to_end(key)`.
        """
        raise NotImplementedError("TODO: implement LRUPrefixBlockCache.match_prefix")

    def put_prefix(self, tokens: Sequence[int]) -> int:
        """Insert/refresh all full prefix blocks for `tokens`, evicting LRU blocks on overflow.

        Requirements:
        - Walk `_prefix_keys(tokens)` in order.
        - If key already exists, refresh recency (`move_to_end`).
        - If inserting a new key would exceed `capacity_blocks`, evict the oldest block
          (`popitem(last=False)`) and increment `self.evictions` (and local return counter).
        - Return number of evictions triggered by this call.
        """
        raise NotImplementedError("TODO: implement LRUPrefixBlockCache.put_prefix")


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
        """Refill elapsed tokens (clamped to `capacity`, immune to negative dt) and try consuming `cost`.

        Requirements:
        - Raise `ValueError` if `cost < 0`.
        - Compute `now = self._clock()`. Only advance when `now > self._last_ts`:
          `dt = now - self._last_ts`, `self._tokens = min(self.capacity, self._tokens + dt * self.rate_per_sec)`,
          and `self._last_ts = now` (ignoring backwards clock jumps without moving `_last_ts` back!).
        - If `self._tokens >= cost`: deduct `cost` and return `True`; otherwise leave tokens unchanged and return `False`.
        """
        raise NotImplementedError("TODO: implement TokenBucketLimiter.allow")


async def run_bounded_retries(
    task_factories: Sequence[Callable[[], Awaitable[T]]],
    max_concurrency: int,
    timeout_s: float,
    max_retries: int = 2,
    base_backoff_s: float = 0.01,
) -> list[T]:
    """Run async tasks with bounded concurrency, per-attempt timeout, backoff retries & cancel safety.

    Requirements:
    - Validate `max_concurrency >= 1`, `timeout_s > 0`, `max_retries >= 0`.
    - Create `sem = asyncio.Semaphore(max_concurrency)`.
    - CRITICAL INVARIANT: `async with sem:` MUST wrap ONLY the single attempt
      (`await asyncio.wait_for(factory(), timeout=timeout_s)`), NEVER the backoff sleep!
    - CRITICAL INVARIANT: Explicitly re-raise `asyncio.CancelledError` without retrying.
    - On other `Exception`s (including `asyncio.TimeoutError`): retry up to `max_retries` times
      with exponential backoff `await asyncio.sleep(base_backoff_s * (2 ** attempt))` OUTSIDE `sem`.
      Re-raise on final failed attempt.
    - Preserve input order in the returned list via `asyncio.gather(...)`.
    """
    raise NotImplementedError("TODO: implement run_bounded_retries")
