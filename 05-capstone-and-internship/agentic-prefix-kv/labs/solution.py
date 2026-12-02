"""Stage 5 Lab (Solution): Multi-Turn Agent Prefix KV Cache with Continuum TTL Keepalive."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class TurnEvent:
    """One LLM inference turn inside a multi-turn Agent session."""

    session_id: str
    turn_idx: int
    start_time: float  # seconds
    tokens: tuple[int, ...]
    tool_wait_s: float = 0.0


@dataclass
class CacheBlockMeta:
    """Metadata for a single cached KV prefix block."""

    block_hash: str
    last_access: float
    pin_until: float


@dataclass(frozen=True)
class SimulationMetrics:
    """Aggregate multi-turn serving metrics for comparing KV policies."""

    total_prompt_tokens: int
    cached_tokens: int
    recomputed_tokens: int
    hit_rate: float
    evictions: int
    avg_jct_ms: float


def chunk_prefix_hashes(tokens: Sequence[int], block_size: int = 4) -> list[str]:
    if block_size <= 0:
        raise ValueError("block_size must be positive")
    n_blocks = len(tokens) // block_size
    hashes: list[str] = []
    prev = "GENESIS"
    for i in range(n_blocks):
        chunk = tokens[i * block_size : (i + 1) * block_size]
        payload = f"{prev}|" + ",".join(str(t) for t in chunk)
        h = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]
        hashes.append(h)
        prev = h
    return hashes


class PrefixKVCache:
    """Fixed-capacity Prefix KV Cache with Continuum-style TTL keepalive for tool waits."""

    def __init__(self, capacity_blocks: int, block_size: int = 4, ttl_s: float = 0.0) -> None:
        if capacity_blocks <= 0:
            raise ValueError("capacity_blocks must be positive")
        if block_size <= 0:
            raise ValueError("block_size must be positive")
        if ttl_s < 0:
            raise ValueError("ttl_s must be non-negative")
        self.capacity_blocks = capacity_blocks
        self.block_size = block_size
        self.ttl_s = ttl_s
        self.blocks: dict[str, CacheBlockMeta] = {}

    def match_and_touch(self, tokens: Sequence[int], now: float) -> int:
        hashes = chunk_prefix_hashes(tokens, self.block_size)
        matched = 0
        for h in hashes:
            meta = self.blocks.get(h)
            if meta is None:
                break
            meta.last_access = now
            matched += 1
        return matched * self.block_size

    def _evict_one(self, now: float, protected: set[str]) -> bool:
        candidates = [
            meta for h, meta in self.blocks.items() if h not in protected
        ]
        if not candidates:
            return False
        expired = [m for m in candidates if m.pin_until <= now]
        if expired:
            victim = min(expired, key=lambda m: (m.last_access, m.block_hash))
        else:
            victim = min(candidates, key=lambda m: (m.pin_until, m.last_access, m.block_hash))
        del self.blocks[victim.block_hash]
        return True

    def insert_and_pin(
        self,
        tokens: Sequence[int],
        now: float,
        ttl_override: float | None = None,
    ) -> int:
        ttl = self.ttl_s if ttl_override is None else ttl_override
        hashes = chunk_prefix_hashes(tokens, self.block_size)
        protected = set(hashes)
        evictions = 0
        for h in hashes:
            if h in self.blocks:
                meta = self.blocks[h]
                meta.last_access = now
                meta.pin_until = max(meta.pin_until, now + ttl)
                continue
            if len(self.blocks) >= self.capacity_blocks:
                if not self._evict_one(now, protected):
                    break
                evictions += 1
            self.blocks[h] = CacheBlockMeta(
                block_hash=h,
                last_access=now,
                pin_until=now + ttl,
            )
        return evictions


def simulate_agent_workload(
    events: Sequence[TurnEvent],
    capacity_blocks: int,
    block_size: int = 4,
    ttl_s: float = 0.0,
    prefill_ms_per_token: float = 0.5,
    decode_ms_per_turn: float = 20.0,
) -> SimulationMetrics:
    cache = PrefixKVCache(capacity_blocks=capacity_blocks, block_size=block_size, ttl_s=ttl_s)
    ordered = sorted(events, key=lambda ev: (ev.start_time, ev.session_id, ev.turn_idx))

    total_prompt = 0
    total_cached = 0
    total_recomputed = 0
    total_evictions = 0
    sess_start: dict[str, float] = {}
    sess_end: dict[str, float] = {}

    for ev in ordered:
        cached = cache.match_and_touch(ev.tokens, now=ev.start_time)
        recomputed = len(ev.tokens) - cached
        turn_ms = recomputed * prefill_ms_per_token + decode_ms_per_turn
        end_time_s = ev.start_time + turn_ms / 1000.0
        ev_ttl = ttl_s if ev.tool_wait_s > 0.0 else 0.0
        total_evictions += cache.insert_and_pin(ev.tokens, now=end_time_s, ttl_override=ev_ttl)

        total_prompt += len(ev.tokens)
        total_cached += cached
        total_recomputed += recomputed

        if ev.session_id not in sess_start:
            sess_start[ev.session_id] = ev.start_time
        sess_end[ev.session_id] = max(sess_end.get(ev.session_id, end_time_s), end_time_s)

    hit_rate = (total_cached / total_prompt) if total_prompt > 0 else 0.0
    if sess_start:
        avg_jct_ms = (
            sum((sess_end[sid] - sess_start[sid]) * 1000.0 for sid in sess_start)
            / len(sess_start)
        )
    else:
        avg_jct_ms = 0.0

    return SimulationMetrics(
        total_prompt_tokens=total_prompt,
        cached_tokens=total_cached,
        recomputed_tokens=total_recomputed,
        hit_rate=hit_rate,
        evictions=total_evictions,
        avg_jct_ms=avg_jct_ms,
    )
