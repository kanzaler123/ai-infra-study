"""Correctness test suite for otel-tracing Kata."""

from __future__ import annotations

import asyncio
import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
GenAITracer = MOD.GenAITracer
build_waterfall = MOD.build_waterfall
compute_llm_cost_summary = MOD.compute_llm_cost_summary
format_traceparent = MOD.format_traceparent
parse_traceparent = MOD.parse_traceparent


class FakeClockMs:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def step(self, delta_ms: float) -> None:
        self.now += delta_ms


class TestOTelTracing(unittest.TestCase):
    def test_w3c_traceparent_roundtrip_and_validation(self):
        tid = "4bf92f3577b34da6a3ce929d0e0e4736"
        sid = "00f067aa0ba902b7"
        hdr = format_traceparent(tid, sid)
        self.assertEqual(hdr, f"00-{tid}-{sid}-01")
        self.assertEqual(parse_traceparent(hdr), (tid, sid))
        with self.assertRaises(ValueError):
            parse_traceparent("invalid-header")

    def test_nested_spans_remote_propagation_and_waterfall(self):
        clk = FakeClockMs(1000.0)
        tracer = GenAITracer(clock_ms=clk)

        with tracer.span("agent.run") as root:
            clk.step(10.0)
            with tracer.span("llm.chat") as llm:
                clk.step(50.0)
                llm.attributes.update(
                    {
                        "gen_ai.usage.input_tokens": 2000,
                        "gen_ai.usage.cache_read.input_tokens": 1600,
                        "gen_ai.usage.output_tokens": 200,
                    }
                )
            hdr = tracer.inject_traceparent()["traceparent"]
            # Simulate downstream MCP server attaching to the same trace via W3C traceparent
            with tracer.span("mcp.tool.exec", remote_traceparent=hdr):
                clk.step(40.0)

        # ContextVars must be cleanly reset outside root span
        self.assertEqual(tracer.inject_traceparent(), {})

        wf = build_waterfall(tracer.spans, root.trace_id)
        self.assertEqual([r["name"] for r in wf], ["agent.run", "llm.chat", "mcp.tool.exec"])
        self.assertEqual([r["depth"] for r in wf], [0, 1, 1])
        self.assertAlmostEqual(wf[0]["duration_ms"], 100.0, places=2)
        self.assertAlmostEqual(wf[1]["pct_of_total"], 50.0, places=2)
        self.assertAlmostEqual(wf[2]["pct_of_total"], 40.0, places=2)

        cost = compute_llm_cost_summary(tracer.spans)
        self.assertEqual(cost["input_tokens"], 2000)
        self.assertEqual(cost["cached_tokens"], 1600)
        self.assertEqual(cost["uncached_input_tokens"], 400)
        self.assertAlmostEqual(cost["cache_hit_rate"], 0.8, places=4)
        # 0.4 * 0.003 + 1.6 * 0.0003 + 0.2 * 0.015 = 0.0012 + 0.00048 + 0.003 = 0.00468
        self.assertAlmostEqual(cost["total_cost_usd"], 0.00468, places=6)

    def test_error_span_marks_status_and_reraises(self):
        tracer = GenAITracer()
        with self.assertRaises(KeyError):
            with tracer.span("tool.bad"):
                raise KeyError("missing_key")
        self.assertEqual(len(tracer.spans), 1)
        self.assertEqual(tracer.spans[0].status, "ERROR")
        self.assertEqual(tracer.spans[0].attributes["error.type"], "KeyError")

    def test_async_concurrent_tasks_preserve_isolated_parents(self):
        tracer = GenAITracer()

        async def branch(name: str, delay: float) -> str:
            with tracer.span(f"worker.{name}") as parent:
                await asyncio.sleep(delay)
                with tracer.span(f"tool.{name}") as child:
                    await asyncio.sleep(0.005)
                    self.assertEqual(child.parent_span_id, parent.span_id)
                return parent.span_id

        async def _run():
            with tracer.span("supervisor.run") as root:
                p_a, p_b = await asyncio.gather(branch("A", 0.02), branch("B", 0.005))
                self.assertNotEqual(p_a, p_b)
            by_name = {s.name: s for s in tracer.spans}
            self.assertEqual(by_name["tool.A"].parent_span_id, by_name["worker.A"].span_id)
            self.assertEqual(by_name["tool.B"].parent_span_id, by_name["worker.B"].span_id)
            self.assertEqual(by_name["worker.A"].parent_span_id, root.span_id)
            self.assertEqual(by_name["worker.B"].parent_span_id, root.span_id)

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
