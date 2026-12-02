import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

RequestSpec = mod.RequestSpec
run_continuous_batching = mod.run_continuous_batching
run_static_batching = mod.run_static_batching


class TestContinuousBatching(unittest.TestCase):
    def test_continuous_eliminates_padding_bubbles_over_static(self):
        reqs = [
            RequestSpec("R1", 0, 8, 2),
            RequestSpec("R2", 0, 2, 10),
            RequestSpec("R3", 0, 12, 2),
            RequestSpec("R4", 0, 4, 8),
        ]
        stat = run_static_batching(reqs, max_batch=2)
        cont = run_continuous_batching(reqs, max_batch=2)

        self.assertLess(cont.total_steps, stat.total_steps)
        self.assertGreater(cont.utilization, stat.utilization)

    def test_chunked_prefill_bounds_step_token_spike(self):
        reqs = [
            RequestSpec("R1", 0, 16, 4),
            RequestSpec("R2", 0, 2, 6),
        ]
        unchunked = run_continuous_batching(reqs, max_batch=2, chunk_budget=None)
        chunked = run_continuous_batching(reqs, max_batch=2, chunk_budget=4)
        self.assertLess(chunked.max_tokens_in_step, unchunked.max_tokens_in_step)

    def test_delayed_arrival_respects_arrive_step(self):
        reqs = [
            RequestSpec("early", 0, 4, 2),
            RequestSpec("late", 5, 4, 2),
        ]
        rep = run_continuous_batching(reqs, max_batch=2)
        # Early finishes at step 3, idle steps 3..4, late runs steps 5..7 -> total 8 steps
        self.assertEqual(rep.total_steps, 8)
        self.assertEqual(rep.busy_slot_steps, 6)


if __name__ == "__main__":
    unittest.main()
