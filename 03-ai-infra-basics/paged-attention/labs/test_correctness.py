import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

PagedKVBlockManager = mod.PagedKVBlockManager


class TestPagedKVBlockManager(unittest.TestCase):
    def test_zero_copy_fork_and_copy_on_write(self):
        mgr = PagedKVBlockManager(num_blocks=8, block_size=4)
        # 6 tokens -> 2 blocks (4 + 2)
        mgr.allocate_sequence("s1", [10, 11, 12, 13, 14, 15])
        self.assertEqual(mgr.used_block_count, 2)

        # Fork shares both blocks with zero new allocations
        mgr.fork_sequence("s1", "s2")
        self.assertEqual(mgr.used_block_count, 2)
        self.assertEqual(mgr.tables["s1"], mgr.tables["s2"])

        # Appending to s2 triggers CoW on last block while block 0 stays shared!
        mgr.append_token("s2", 99)
        self.assertEqual(mgr.cow_events, 1)
        self.assertEqual(mgr.used_block_count, 3)
        self.assertEqual(mgr.tables["s1"][0], mgr.tables["s2"][0])
        self.assertNotEqual(mgr.tables["s1"][1], mgr.tables["s2"][1])
        self.assertEqual(mgr.read_sequence_tokens("s1"), [10, 11, 12, 13, 14, 15])
        self.assertEqual(mgr.read_sequence_tokens("s2"), [10, 11, 12, 13, 14, 15, 99])

        # Freeing s1 preserves shared block 0 for s2, freeing only s1's private block
        mgr.free_sequence("s1")
        self.assertEqual(mgr.used_block_count, 2)
        self.assertEqual(mgr.read_sequence_tokens("s2"), [10, 11, 12, 13, 14, 15, 99])

        mgr.free_sequence("s2")
        self.assertEqual(mgr.used_block_count, 0)

    def test_append_across_block_boundary_without_unnecessary_cow(self):
        mgr = PagedKVBlockManager(num_blocks=6, block_size=4)
        # Exactly 1 full shared block
        mgr.allocate_sequence("p1", [1, 2, 3, 4])
        mgr.fork_sequence("p1", "p2")
        # Appending to full shared block allocates a fresh block directly (no CoW needed!)
        mgr.append_token("p2", 5)
        self.assertEqual(mgr.cow_events, 0)
        self.assertEqual(mgr.used_block_count, 2)
        self.assertEqual(mgr.read_sequence_tokens("p1"), [1, 2, 3, 4])
        self.assertEqual(mgr.read_sequence_tokens("p2"), [1, 2, 3, 4, 5])

    def test_oom_raises_memory_error(self):
        mgr = PagedKVBlockManager(num_blocks=2, block_size=4)
        with self.assertRaises(MemoryError):
            mgr.allocate_sequence("huge", list(range(12)))


if __name__ == "__main__":
    unittest.main()
