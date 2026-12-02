"""Correctness test suite for minimal-harness Kata."""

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
BudgetConfig = MOD.BudgetConfig
BudgetGuard = MOD.BudgetGuard
HarnessState = MOD.HarnessState
LLMTurn = MOD.LLMTurn
MinimalAgentHarness = MOD.MinimalAgentHarness
ToolRegistry = MOD.ToolRegistry


class TestMinimalHarness(unittest.TestCase):
    def test_tool_registry_deterministic_order_and_safe_invoke(self):
        reg = ToolRegistry()
        reg.register("z_tool", lambda _: "z")
        reg.register("a_tool", lambda a: str(a["x"] * 2))
        reg.register("bad_tool", lambda _: (_ for _ in ()).throw(ValueError("bad arg")))

        self.assertEqual(reg.list_names(), ["a_tool", "bad_tool", "z_tool"])
        self.assertEqual(reg.invoke("a_tool", {"x": 21}), (True, "42"))
        ok_u, msg_u = reg.invoke("missing", {})
        self.assertFalse(ok_u)
        self.assertIn("[ERROR]", msg_u)
        ok_b, msg_b = reg.invoke("bad_tool", {})
        self.assertFalse(ok_b)
        self.assertIn("ValueError", msg_b)

    def test_budget_guard_enforces_steps_tokens_and_cost(self):
        guard = BudgetGuard(BudgetConfig(max_steps=3, max_tokens=500, max_cost_usd=0.05))
        self.assertIsNone(guard.check(1))
        guard.record_usage(200, 100, 0.02)
        self.assertEqual(guard.total_tokens, 300)
        self.assertIsNone(guard.check(3))
        self.assertIn("max_steps", guard.check(4) or "")

        guard.record_usage(250, 0, 0.01)
        self.assertIn("max_tokens", guard.check(2) or "")

        guard2 = BudgetGuard(BudgetConfig(max_steps=10, max_tokens=10000, max_cost_usd=0.03))
        guard2.record_usage(10, 10, 0.04)
        self.assertIn("max_cost", guard2.check(1) or "")

    def test_end_to_end_multi_turn_harness_with_event_callback(self):
        reg = ToolRegistry()
        reg.register("read_cfg", lambda a: f"{a['file']}:kv_block=16")
        reg.register("search_mem", lambda a: f"hit({a['q']}):static_prefix")
        streamed = []
        turn_i = {"n": 0}

        def scripted_llm(messages, tools):
            turn_i["n"] += 1
            self.assertEqual(tools, ["read_cfg", "search_mem"])
            if turn_i["n"] == 1:
                return LLMTurn(
                    content="Inspecting config and memory.",
                    tool_calls=[
                        {"id": "c1", "name": "read_cfg", "args": {"file": "vllm.yaml"}},
                        {"id": "c2", "name": "search_mem", "args": {"q": "prefix"}},
                    ],
                    prompt_tokens=200,
                    completion_tokens=40,
                    cost_usd=0.002,
                )
            joined = " ".join(m["content"] for m in messages if m["role"] == "tool")
            self.assertIn("kv_block=16", joined)
            self.assertIn("static_prefix", joined)
            return LLMTurn(
                content="Audit passed: kv_block=16 with static_prefix.",
                prompt_tokens=280,
                completion_tokens=30,
                cost_usd=0.003,
            )

        harness = MinimalAgentHarness(
            scripted_llm,
            reg,
            budget=BudgetConfig(max_steps=5, max_tokens=2000, max_cost_usd=0.5),
            on_event=streamed.append,
        )
        res = harness.run("Audit vllm config")
        self.assertEqual(res.final_state, HarnessState.COMPLETED)
        self.assertEqual(res.steps, 2)
        self.assertEqual(res.total_tokens, 550)
        self.assertAlmostEqual(res.total_cost_usd, 0.005, places=6)
        self.assertEqual(streamed, res.events)
        kinds = [e.kind for e in res.events]
        self.assertIn("run_started", kinds)
        self.assertIn("tool_executed", kinds)
        self.assertIn("run_finished", kinds)

    def test_harness_aborts_on_token_budget_breach(self):
        reg = ToolRegistry()
        reg.register("ping", lambda _: "pong")

        def pricey_llm(_messages, _tools):
            return LLMTurn(
                tool_calls=[{"id": "c1", "name": "ping", "args": {}}],
                prompt_tokens=400,
                completion_tokens=200,
                cost_usd=0.01,
            )

        harness = MinimalAgentHarness(pricey_llm, reg, budget=BudgetConfig(max_steps=10, max_tokens=500))
        res = harness.run("burn tokens")
        self.assertEqual(res.final_state, HarnessState.FAILED)
        self.assertIn("max_tokens", res.error or "")
        self.assertTrue(any(e.kind == "budget_exceeded" for e in res.events))


if __name__ == "__main__":
    unittest.main()
