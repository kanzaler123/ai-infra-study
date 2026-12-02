"""Correctness test suite for trajectory-replay Kata."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
CassetteDriftError = MOD.CassetteDriftError
MockReplayEngine = MOD.MockReplayEngine
TrajectoryCassette = MOD.TrajectoryCassette
TrajectoryRecorder = MOD.TrajectoryRecorder
canonical_args_hash = MOD.canonical_args_hash
summarize_failure_taxonomy = MOD.summarize_failure_taxonomy


class TestTrajectoryReplay(unittest.TestCase):
    def test_canonical_args_hash_strips_volatile_keys_and_ignores_key_order(self):
        h1 = canonical_args_hash({"q": "auth", "limit": 5, "request_id": "req-1", "timestamp": 100})
        h2 = canonical_args_hash({"limit": 5, "q": "auth", "trace_id": "tr-9", "timestamp": 999})
        h3 = canonical_args_hash({"q": "billing", "limit": 5})
        self.assertEqual(h1, h2)
        self.assertNotEqual(h1, h3)

    def test_record_serialize_and_zero_side_effect_replay(self):
        side_effects = {"calls": 0}

        def charge_refund(args):
            side_effects["calls"] += 1
            return {"refunded": args["order_id"], "usd": args["usd"]}

        rec = TrajectoryRecorder("run-replay-1", {"refund": charge_refund})
        i1 = rec.call(1, "refund", {"order_id": "ord-7", "usd": 20, "request_id": "r1"})
        self.assertTrue(i1.ok)
        self.assertEqual(side_effects["calls"], 1)

        # Roundtrip through JSON cassette on disk/memory
        loaded = TrajectoryCassette.from_json(rec.cassette.to_json())
        engine = MockReplayEngine(loaded)
        replayed = engine.replay_call(1, "refund", {"usd": 20, "order_id": "ord-7", "timestamp": 123456})
        self.assertEqual(replayed.result, {"refunded": "ord-7", "usd": 20})
        self.assertEqual(engine.replayed_count, 1)
        # Critical invariant: live tool was NEVER called again!
        self.assertEqual(side_effects["calls"], 1)

    def test_replay_engine_detects_step_tool_and_args_drift(self):
        rec = TrajectoryRecorder("run-drift", {"search": lambda a: f"hits:{a['q']}"})
        rec.call(1, "search", {"q": "kv_cache"})
        engine = MockReplayEngine(rec.cassette)

        with self.assertRaises(CassetteDriftError) as c_step:
            engine.replay_call(2, "search", {"q": "kv_cache"})
        self.assertEqual(c_step.exception.drift_kind, "STEP_MISSING")

        with self.assertRaises(CassetteDriftError) as c_tool:
            engine.replay_call(1, "delete_file", {"q": "kv_cache"})
        self.assertEqual(c_tool.exception.drift_kind, "TOOL_DRIFT")

        with self.assertRaises(CassetteDriftError) as c_args:
            engine.replay_call(1, "search", {"q": "different_query"})
        self.assertEqual(c_args.exception.drift_kind, "ARGS_DRIFT")

    def test_failure_taxonomy_pareto_summary(self):
        cassettes = [
            TrajectoryCassette("r1", failure_tag="retrieval_miss"),
            TrajectoryCassette("r2", failure_tag="arg_schema_error"),
            TrajectoryCassette("r3", failure_tag="retrieval_miss"),
            TrajectoryCassette("r4", failure_tag=None),
            TrajectoryCassette("r5", failure_tag="arg_schema_error"),
            TrajectoryCassette("r6", failure_tag="retrieval_miss"),
            TrajectoryCassette("r7", failure_tag="tool_loop"),
        ]
        summary = summarize_failure_taxonomy(cassettes)
        self.assertEqual(summary, [("retrieval_miss", 3), ("arg_schema_error", 2), ("tool_loop", 1)])


if __name__ == "__main__":
    unittest.main()
