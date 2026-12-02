"""Stage 5 Fault-Injection Drills (`agentic-prefix-kv`).

Demonstrates 3 real production Prefix KV Cache bugs against `solution.py`:
  1. Dynamic timestamp at token 0 busts 100% of multi-turn prefix cache hits.
  2. Unchained per-block hashing causes silent KV corruption (false-positive cache hit).
  3. Immediate eviction (TTL=0) during sandbox tool waits causes recompute storm vs Continuum TTL.
"""

from __future__ import annotations

import hashlib
from solution import TurnEvent, chunk_prefix_hashes, simulate_agent_workload


def drill_1_timestamp_prefix_bust() -> None:
    base_sys = tuple(range(1, 17))  # 16-token system prompt (4 blocks)
    stable_events = [
        TurnEvent("a1", t, t * 1.0, base_sys + tuple(range(100, 100 + 4 * (t + 1))))
        for t in range(4)
    ]
    busted_events = [
        TurnEvent("a1", t, t * 1.0, (9000 + t,) + base_sys[1:] + tuple(range(100, 100 + 4 * (t + 1))))
        for t in range(4)
    ]
    m_stable = simulate_agent_workload(stable_events, capacity_blocks=32, block_size=4, ttl_s=5.0)
    m_busted = simulate_agent_workload(busted_events, capacity_blocks=32, block_size=4, ttl_s=5.0)
    assert m_stable.hit_rate > 0.60 and m_busted.hit_rate == 0.0
    print(
        f"[BUG 1 REPRODUCED] Dynamic timestamp at token 0: "
        f"stable_hit={m_stable.hit_rate:.1%} -> busted_hit={m_busted.hit_rate:.1%}"
    )


def drill_2_unchained_hash_collision() -> None:
    def buggy_unchained_hashes(tokens: tuple[int, ...], block_size: int = 4) -> list[str]:
        return [
            hashlib.sha256(str(tokens[i : i + block_size]).encode()).hexdigest()[:16]
            for i in range(0, len(tokens) - block_size + 1, block_size)
        ]

    seq_a = (1, 2, 3, 4, 50, 51, 52, 53)
    seq_b = (9, 9, 9, 9, 50, 51, 52, 53)  # Different block 0 -> KV of block 1 is DIFFERENT!
    bad_a, bad_b = buggy_unchained_hashes(seq_a), buggy_unchained_hashes(seq_b)
    good_a, good_b = chunk_prefix_hashes(seq_a), chunk_prefix_hashes(seq_b)
    assert bad_a[1] == bad_b[1], "Expected unchained hash to falsely collide on block 1"
    assert good_a[1] != good_b[1], "Chained hash must distinguish different prefix histories"
    print(
        f"[BUG 2 REPRODUCED] Unchained hash falsely collides block 1 ({bad_a[1]} == {bad_b[1]}); "
        f"chained hash separates them ({good_a[1]} != {good_b[1]})"
    )


def drill_3_zero_ttl_tool_wait_storm() -> None:
    agent_prefix = tuple(range(10, 22))
    events = [
        TurnEvent("coder", 0, 0.0, agent_prefix, tool_wait_s=2.0),
        TurnEvent("bg-1", 0, 0.4, (301, 302, 303, 304, 305, 306, 307, 308)),
        TurnEvent("bg-2", 0, 0.8, (401, 402, 403, 404, 405, 406, 407, 408)),
        TurnEvent("bg-3", 0, 1.2, (501, 502, 503, 504, 505, 506, 507, 508)),
        TurnEvent("coder", 1, 2.0, agent_prefix + (99, 98, 97, 96)),
    ]
    m0 = simulate_agent_workload(events, capacity_blocks=5, block_size=4, ttl_s=0.0)
    m_ttl = simulate_agent_workload(events, capacity_blocks=5, block_size=4, ttl_s=3.0)
    assert m0.cached_tokens == 0 and m_ttl.cached_tokens == 12
    print(
        f"[BUG 3 REPRODUCED] Tool-wait eviction storm: "
        f"TTL=0 cached={m0.cached_tokens} tok (recompute={m0.recomputed_tokens}) vs "
        f"TTL=3s cached={m_ttl.cached_tokens} tok (recompute={m_ttl.recomputed_tokens})"
    )


if __name__ == "__main__":
    drill_1_timestamp_prefix_bust()
    drill_2_unchained_hash_collision()
    drill_3_zero_ttl_tool_wait_storm()
    print("All 3 Prefix KV fault-injection drills verified.")
