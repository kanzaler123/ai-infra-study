import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
TurnEvent = TARGET.TurnEvent
PrefixKVCache = TARGET.PrefixKVCache
chunk_prefix_hashes = TARGET.chunk_prefix_hashes
simulate_agent_workload = TARGET.simulate_agent_workload


class TestAgenticPrefixKV(unittest.TestCase):
    def test_chained_prefix_hash_invalidates_downstream_on_token0_change(self):
        base = (10, 11, 12, 13, 20, 21, 22, 23, 30, 31)  # 2 full blocks + 2 tail tokens
        busted = (99, 11, 12, 13, 20, 21, 22, 23, 30, 31)
        h_base = chunk_prefix_hashes(base, block_size=4)
        h_busted = chunk_prefix_hashes(busted, block_size=4)
        self.assertEqual(len(h_base), 2)
        self.assertEqual(len(h_busted), 2)
        self.assertNotEqual(h_base[0], h_busted[0])
        # Chaining invariant: identical second block tokens still produce different hashes!
        self.assertNotEqual(h_base[1], h_busted[1])

    def test_prefix_match_stops_at_first_miss(self):
        cache = PrefixKVCache(capacity_blocks=8, block_size=4, ttl_s=5.0)
        seq = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
        cache.insert_and_pin(seq, now=1.0)
        # Same first block, different second block, same third block -> only block 0 matches!
        diverged = (1, 2, 3, 4, 99, 6, 7, 8, 9, 10, 11, 12)
        self.assertEqual(cache.match_and_touch(diverged, now=2.0), 4)
        self.assertEqual(cache.match_and_touch(seq, now=2.1), 12)

    def test_ttl_keepalive_beats_immediate_eviction_during_tool_wait(self):
        # Agent A has a 3-block (12 tokens) prefix and pauses 2.5s for a sandbox tool call.
        # Meanwhile short single-turn noise requests flood the 5-block cache!
        agent_t0 = tuple(range(100, 112))  # 3 blocks
        agent_t1 = agent_t0 + (200, 201, 202, 203)  # 4 blocks (reuses 3 blocks)
        events = [
            TurnEvent("agent-A", 0, 0.0, agent_t0, tool_wait_s=2.5),
            # Noise requests arrive during agent-A's 2.5s tool pause (each needs 2 blocks)
            TurnEvent("noise-1", 0, 0.5, (501, 502, 503, 504, 505, 506, 507, 508)),
            TurnEvent("noise-2", 0, 1.0, (601, 602, 603, 604, 605, 606, 607, 608)),
            TurnEvent("noise-3", 0, 1.5, (701, 702, 703, 704, 705, 706, 707, 708)),
            # Agent A resumes at t=2.5s
            TurnEvent("agent-A", 1, 2.5, agent_t1, tool_wait_s=0.0),
        ]
        # Immediate eviction (ttl_s=0.0): noise evicts agent-A's prefix before t=2.5s
        m_no_ttl = simulate_agent_workload(events, capacity_blocks=5, block_size=4, ttl_s=0.0)
        # Continuum TTL keepalive (ttl_s=3.5s): agent-A's 3 blocks stay pinned; noise evicts older noise
        m_ttl = simulate_agent_workload(events, capacity_blocks=5, block_size=4, ttl_s=3.5)

        self.assertEqual(m_no_ttl.cached_tokens, 0)
        self.assertEqual(m_ttl.cached_tokens, 12)
        self.assertGreater(m_ttl.hit_rate, m_no_ttl.hit_rate)
        self.assertLess(m_ttl.recomputed_tokens, m_no_ttl.recomputed_tokens)
        self.assertLess(m_ttl.avg_jct_ms, m_no_ttl.avg_jct_ms)

    def test_all_pinned_overflow_falls_back_gracefully_without_deadlock(self):
        cache = PrefixKVCache(capacity_blocks=2, block_size=4, ttl_s=100.0)
        cache.insert_and_pin((1, 2, 3, 4, 5, 6, 7, 8), now=0.0)  # pins until t=100
        evicted = cache.insert_and_pin((9, 10, 11, 12), now=1.0)  # must evict 1 pinned block
        self.assertEqual(evicted, 1)
        self.assertLessEqual(len(cache.blocks), 2)

    def test_conservation_and_multi_turn_jct_accounting(self):
        sys_prefix = tuple(range(1, 9))  # 2 blocks
        events = [
            TurnEvent("s1", 0, 0.0, sys_prefix + (10, 11, 12, 13)),
            TurnEvent("s1", 1, 1.0, sys_prefix + (10, 11, 12, 13, 14, 15, 16, 17)),
            TurnEvent("s2", 0, 0.2, sys_prefix + (20, 21, 22, 23)),
        ]
        m = simulate_agent_workload(events, capacity_blocks=16, block_size=4, ttl_s=5.0)
        self.assertEqual(m.cached_tokens + m.recomputed_tokens, m.total_prompt_tokens)
        # s2 reuses 8 tokens of sys_prefix; s1 turn 1 reuses 12 tokens -> total cached = 20
        self.assertEqual(m.cached_tokens, 20)
        self.assertAlmostEqual(m.hit_rate, 20 / 40, places=6)


if __name__ == "__main__":
    unittest.main()
