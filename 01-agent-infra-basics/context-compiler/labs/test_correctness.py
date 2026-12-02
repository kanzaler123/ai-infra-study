"""Correctness test suite for context-compiler Kata."""

from __future__ import annotations

import copy
import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
ContextCompiler = MOD.ContextCompiler
approx_tokens = MOD.approx_tokens


class TestContextCompiler(unittest.TestCase):
    def test_approx_tokens_baseline(self):
        self.assertEqual(approx_tokens(""), 1)
        self.assertEqual(approx_tokens("abcd"), 1)
        self.assertEqual(approx_tokens("abcde"), 2)

    def test_large_tool_output_externalized_recoverable_and_non_mutating(self):
        compiler = ContextCompiler(max_tokens=300, externalize_threshold_chars=100)
        huge_log = "ERROR line\n" * 80
        history = [{"role": "user", "content": "check logs"}, {"role": "tool", "content": huge_log}]
        snapshot = copy.deepcopy(history)

        res = compiler.compile("You are a deterministic coding agent.", history)
        self.assertEqual(history, snapshot, "compile() must NOT mutate caller history")
        self.assertEqual(len(res.artifact_store), 1)
        handle = next(iter(res.artifact_store))
        self.assertEqual(res.artifact_store[handle], huge_log)
        self.assertIn(handle, res.messages[-1]["content"])
        self.assertLessEqual(res.total_tokens, 300)
        self.assertEqual(compiler.read_artifact(handle, 0, 10), "ERROR line")
        with self.assertRaises(KeyError):
            compiler.read_artifact("art_nonexistent")

    def test_prefix_hash_stable_across_turns_with_dynamic_footer_at_tail(self):
        compiler = ContextCompiler(max_tokens=200)
        sys_prompt = "STATIC_SYSTEM_RULES_V1"
        c1 = compiler.compile(sys_prompt, [{"role": "user", "content": "turn 1"}], dynamic_footer="time=10:00:01")
        c2 = compiler.compile(
            sys_prompt,
            [{"role": "user", "content": "turn 1"}, {"role": "assistant", "content": "ok"}, {"role": "user", "content": "turn 2"}],
            dynamic_footer="time=10:00:09",
        )
        self.assertEqual(c1.prefix_hash, c2.prefix_hash)
        self.assertEqual(c1.messages[0], c2.messages[0])
        self.assertIn("time=10:00:09", c2.messages[-1]["content"])

    def test_budget_enforced_and_oldest_turns_dropped(self):
        compiler = ContextCompiler(max_tokens=60, externalize_threshold_chars=500)
        history = [{"role": "user", "content": f"message_{i} " + ("x" * 60)} for i in range(6)]
        res = compiler.compile("SYS", history)
        self.assertLessEqual(res.total_tokens, 60)
        self.assertGreater(res.dropped_count, 0)
        self.assertIn("message_5", res.messages[-1]["content"])


if __name__ == "__main__":
    unittest.main()
