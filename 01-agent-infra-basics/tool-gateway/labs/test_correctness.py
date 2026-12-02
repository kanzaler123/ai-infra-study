"""Correctness test suite for tool-gateway Kata."""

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
BreakerState = MOD.BreakerState
RiskTier = MOD.RiskTier
SlidingWindowCircuitBreaker = MOD.SlidingWindowCircuitBreaker
TokenBucket = MOD.TokenBucket
ToolGateway = MOD.ToolGateway
classify_risk = MOD.classify_risk
redact_secrets = MOD.redact_secrets


class FakeClock:
    def __init__(self, start: float = 100.0) -> None:
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, delta: float) -> None:
        self.t += delta


class TestToolGateway(unittest.TestCase):
    def test_risk_classifier_tiers_and_escalation(self):
        self.assertEqual(classify_risk("read_file"), RiskTier.READ)
        self.assertEqual(classify_risk("update_draft"), RiskTier.WRITE)
        self.assertEqual(classify_risk("drop_table", declared_tier=RiskTier.READ), RiskTier.DANGEROUS)
        self.assertEqual(classify_risk("mystery_op"), RiskTier.WRITE)

    def test_secret_redactor_masks_keys_and_passwords(self):
        raw = "key=sk-proj1234567890abcdef aws=AKIA1234567890ABCDEF password=hunter2 Bearer tok_abcdef123456"
        out = redact_secrets(raw)
        self.assertNotIn("sk-proj", out)
        self.assertNotIn("AKIA1234567890ABCDEF", out)
        self.assertNotIn("hunter2", out)
        self.assertNotIn("tok_abcdef123456", out)
        self.assertIn("[REDACTED]", out)

    def test_token_bucket_burst_and_refill(self):
        clk = FakeClock()
        bucket = TokenBucket(capacity=2.0, refill_rate=1.0, clock=clk)
        self.assertEqual(bucket.try_acquire(), (True, 0.0))
        self.assertEqual(bucket.try_acquire(), (True, 0.0))
        ok, wait = bucket.try_acquire()
        self.assertFalse(ok)
        self.assertAlmostEqual(wait, 1.0, places=3)
        clk.advance(1.0)
        self.assertEqual(bucket.try_acquire(), (True, 0.0))

    def test_sliding_window_circuit_breaker_lifecycle(self):
        clk = FakeClock()
        cb = SlidingWindowCircuitBreaker(failure_threshold=3, window_s=5.0, recovery_timeout_s=10.0, clock=clk)
        cb.record_failure()
        clk.advance(6.0)  # Old failure falls outside 5s sliding window!
        cb.record_failure()
        cb.record_failure()
        self.assertEqual(cb.state, BreakerState.CLOSED)
        cb.record_failure()  # 3rd failure inside window -> OPEN
        self.assertEqual(cb.state, BreakerState.OPEN)
        self.assertFalse(cb.allow_request())

        clk.advance(10.0)
        self.assertTrue(cb.allow_request())  # Single HALF_OPEN probe allowed
        self.assertEqual(cb.state, BreakerState.HALF_OPEN)
        self.assertFalse(cb.allow_request())  # Concurrent 2nd probe rejected
        cb.record_success()
        self.assertEqual(cb.state, BreakerState.CLOSED)

    def test_gateway_hitl_approval_breaker_and_output_redaction(self):
        clk = FakeClock()
        approvals: list[str] = []

        def hook(name, _args, _tier):
            approvals.append(name)
            return name == "delete_temp"

        gw = ToolGateway(approval_hook=hook, clock=clk)
        gw.register("delete_prod", lambda _: "wiped", risk=RiskTier.DANGEROUS)
        gw.register("delete_temp", lambda _: "removed", risk=RiskTier.DANGEROUS)

        calls = {"n": 0}

        def flaky(_args):
            calls["n"] += 1
            if calls["n"] <= 2:
                raise ConnectionError("upstream 503 with secret=my_db_pass")
            return "data token=sk-live1234567890abcdef"

        gw.register("get_profile", flaky, failure_threshold=2, recovery_timeout_s=5.0, capacity=10.0)

        r_deny = gw.execute("delete_prod", {"target": "users"})
        self.assertEqual(r_deny["code"], "APPROVAL_DENIED")
        r_ok = gw.execute("delete_temp", {"target": "cache"})
        self.assertTrue(r_ok["ok"])
        self.assertEqual(approvals, ["delete_prod", "delete_temp"])

        e1 = gw.execute("get_profile", {})
        self.assertEqual(e1["code"], "EXECUTION_ERROR")
        self.assertNotIn("my_db_pass", e1["output"])
        e2 = gw.execute("get_profile", {})
        self.assertEqual(e2["code"], "EXECUTION_ERROR")
        # Now circuit must be OPEN -> zero upstream calls
        e3 = gw.execute("get_profile", {})
        self.assertEqual(e3["code"], "CIRCUIT_OPEN")
        self.assertEqual(calls["n"], 2)

        clk.advance(5.0)
        recovered = gw.execute("get_profile", {})
        self.assertTrue(recovered["ok"])
        self.assertNotIn("sk-live", recovered["output"])
        self.assertIn("[REDACTED]", recovered["output"])


if __name__ == "__main__":
    unittest.main()
