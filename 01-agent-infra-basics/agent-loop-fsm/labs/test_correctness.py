"""Correctness test suite for agent-loop-fsm Kata."""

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
AgentState = MOD.AgentState
AgentTurn = MOD.AgentTurn
ExplicitFSMAgent = MOD.ExplicitFSMAgent
canonical_tool_signature = MOD.canonical_tool_signature


class TestExplicitFSMAgent(unittest.TestCase):
    def test_canonical_signature_ignores_dict_key_order(self):
        sig1 = canonical_tool_signature([{"name": "query", "args": {"a": 1, "b": {"y": 2, "x": 3}}}])
        sig2 = canonical_tool_signature([{"name": "query", "args": {"b": {"x": 3, "y": 2}, "a": 1}}])
        self.assertEqual(sig1, sig2)

    def test_normal_tool_then_answer_completes_and_streams_events(self):
        calls = {"n": 0}
        streamed: list[tuple[str, dict]] = []

        def fake_llm(messages):
            calls["n"] += 1
            if calls["n"] == 1:
                return AgentTurn("tool_calls", tool_calls=[{"name": "add", "args": {"a": 3, "b": 4}}])
            self.assertIn("7", messages[-1]["content"])
            return AgentTurn("end_turn", content="Result is 7")

        agent = ExplicitFSMAgent(
            fake_llm,
            {"add": lambda a: str(a["a"] + a["b"])},
            on_event=lambda ev, p: streamed.append((ev, p)),
        )
        trace = agent.run("What is 3 + 4?")
        self.assertEqual(trace.final_state, AgentState.COMPLETED)
        self.assertEqual(trace.answer, "Result is 7")
        self.assertEqual(trace.steps, 2)
        self.assertEqual(streamed, trace.events)
        states = [p["to"] for ev, p in trace.events if ev == "state"]
        self.assertEqual(states, ["INIT", "THINKING", "ACTING", "OBSERVING", "THINKING", "COMPLETED"])

    def test_spin_loop_breaker_triggers_even_with_reordered_keys(self):
        step_i = {"n": 0}

        def stuck_llm(_messages):
            step_i["n"] += 1
            args = {"path": "missing.py", "mode": "r"} if step_i["n"] % 2 else {"mode": "r", "path": "missing.py"}
            return AgentTurn("tool_calls", tool_calls=[{"name": "read", "args": args}])

        agent = ExplicitFSMAgent(stuck_llm, {"read": lambda _: "FileNotFound"}, max_steps=10, spin_limit=3)
        trace = agent.run("read missing file")
        self.assertEqual(trace.final_state, AgentState.FAILED)
        self.assertIn("Spin loop", trace.error or "")
        self.assertEqual(trace.steps, 3)
        self.assertTrue(any(ev == "breaker" and p.get("reason") == "spin_loop" for ev, p in trace.events))

    def test_recoverable_tool_exception_and_unknown_tool_allow_self_heal(self):
        turn = {"n": 0}

        def healing_llm(messages):
            turn["n"] += 1
            if turn["n"] == 1:
                return AgentTurn("tool_calls", tool_calls=[{"name": "ghost_tool", "args": {}}])
            if turn["n"] == 2:
                self.assertIn("[ERROR]", messages[-1]["content"])
                return AgentTurn("tool_calls", tool_calls=[{"name": "div", "args": {"a": 10, "b": 0}}])
            self.assertIn("ZeroDivisionError", messages[-1]["content"])
            return AgentTurn("end_turn", content="Recovered safely")

        agent = ExplicitFSMAgent(healing_llm, {"div": lambda a: str(a["a"] / a["b"])}, max_steps=5)
        trace = agent.run("try tools")
        self.assertEqual(trace.final_state, AgentState.COMPLETED)
        self.assertEqual(trace.answer, "Recovered safely")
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
        self.assertTrue(any(ev == "breaker" and p.get("reason") == "max_steps" for ev, p in trace.events))


if __name__ == "__main__":
    unittest.main()
