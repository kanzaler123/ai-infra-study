import unittest

from starter import AgentState, AgentTurn, ExplicitFSMAgent


class TestExplicitFSMAgent(unittest.TestCase):
    def test_normal_tool_then_answer_completes(self):
        calls = {"n": 0}

        def fake_llm(messages):
            calls["n"] += 1
            if calls["n"] == 1:
                return AgentTurn("tool_calls", tool_calls=[{"name": "add", "args": {"a": 3, "b": 4}}])
            self.assertIn("7", messages[-1]["content"])
            return AgentTurn("end_turn", content="Result is 7")

        agent = ExplicitFSMAgent(fake_llm, {"add": lambda a: str(a["a"] + a["b"])})
        trace = agent.run("What is 3 + 4?")
        self.assertEqual(trace.final_state, AgentState.COMPLETED)
        self.assertEqual(trace.answer, "Result is 7")
        self.assertEqual(trace.steps, 2)

    def test_spin_loop_breaker_triggers(self):
        def stuck_llm(_messages):
            return AgentTurn("tool_calls", tool_calls=[{"name": "read", "args": {"path": "missing.py"}}])

        agent = ExplicitFSMAgent(stuck_llm, {"read": lambda _: "FileNotFound"}, max_steps=10, spin_limit=3)
        trace = agent.run("read missing file")
        self.assertEqual(trace.final_state, AgentState.FAILED)
        self.assertIn("Spin loop", trace.error or "")
        self.assertEqual(trace.steps, 3)

    def test_max_steps_cap(self):
        idx = {"i": 0}

        def endless_llm(_messages):
            idx["i"] += 1
            return AgentTurn("tool_calls", tool_calls=[{"name": "echo", "args": {"n": idx["i"]}}])

        agent = ExplicitFSMAgent(endless_llm, {"echo": lambda a: str(a["n"])}, max_steps=4)
        trace = agent.run("loop forever")
        self.assertEqual(trace.final_state, AgentState.FAILED)
        self.assertEqual(trace.steps, 4)


if __name__ == "__main__":
    unittest.main()
