import unittest

from starter import ContextCompiler


class TestContextCompiler(unittest.TestCase):
    def test_large_tool_output_externalized_and_recoverable(self):
        compiler = ContextCompiler(max_tokens=300, externalize_threshold_chars=100)
        huge_log = "ERROR line\n" * 80
        res = compiler.compile(
            "You are a deterministic coding agent.",
            [{"role": "user", "content": "check logs"}, {"role": "tool", "content": huge_log}],
        )
        self.assertEqual(len(res.artifact_store), 1)
        handle = next(iter(res.artifact_store))
        self.assertEqual(res.artifact_store[handle], huge_log)
        self.assertIn(handle, res.messages[-1]["content"])
        self.assertLessEqual(res.total_tokens, 300)

    def test_prefix_hash_stable_across_turns(self):
        compiler = ContextCompiler(max_tokens=200)
        sys_prompt = "STATIC_SYSTEM_RULES_V1"
        c1 = compiler.compile(sys_prompt, [{"role": "user", "content": "turn 1"}])
        c2 = compiler.compile(
            sys_prompt,
            [{"role": "user", "content": "turn 1"}, {"role": "assistant", "content": "ok"}, {"role": "user", "content": "turn 2"}],
        )
        self.assertEqual(c1.prefix_hash, c2.prefix_hash)
        self.assertEqual(c1.messages[0], c2.messages[0])


if __name__ == "__main__":
    unittest.main()
