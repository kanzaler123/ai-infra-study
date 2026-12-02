import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
StickyCanaryRouter = mod.StickyCanaryRouter
evaluate_shadow_replay = mod.evaluate_shadow_replay
cluster_failed_trajectories = mod.cluster_failed_trajectories
TenantBudgetCircuitBreaker = mod.TenantBudgetCircuitBreaker


class TestAgentProdFlywheel(unittest.TestCase):
    def test_sticky_canary_determinism_and_monotonic_ramp(self):
        r10 = StickyCanaryRouter("bundle-v1", "bundle-v2", canary_bps=1000, salt="rollout-A")
        r30 = StickyCanaryRouter("bundle-v1", "bundle-v2", canary_bps=3000, salt="rollout-A")

        # Same session_id always routes identically (100% session stickiness)
        first = r10.route("sess-alpha")
        for _ in range(10):
            self.assertEqual(r10.route("sess-alpha"), first)

        # Monotonic ramp: every session in 10% canary stays in 30% canary
        canary_10 = 0
        canary_30 = 0
        for i in range(500):
            key = f"sess-{i}"
            d10 = r10.route(key)
            d30 = r30.route(key)
            self.assertEqual(d10["bucket"], d30["bucket"])
            if d10["variant"] == "canary":
                canary_10 += 1
                self.assertEqual(d30["variant"], "canary")
            if d30["variant"] == "canary":
                canary_30 += 1
        self.assertGreater(canary_10, 20)
        self.assertGreater(canary_30, canary_10)

        with self.assertRaises(ValueError):
            StickyCanaryRouter("v1", "v2", canary_bps=10001)

    def test_shadow_replay_promote_and_multi_guardrail_rollback(self):
        good_pairs = [
            {
                "task_id": f"t-{i}",
                "baseline": {"success": i < 18, "latency_ms": 1000.0, "cost_usd": 0.10, "security_violation": False},
                "canary": {"success": i < 19, "latency_ms": 1100.0, "cost_usd": 0.11, "security_violation": False},
            }
            for i in range(20)
        ]
        res_ok = evaluate_shadow_replay(good_pairs)
        self.assertEqual(res_ok["decision"], "promote")
        self.assertEqual(res_ok["reasons"], [])
        self.assertAlmostEqual(res_ok["sr_delta"], 0.05, places=6)

        # Canary has security regression + cost spike + p95 latency jump -> rollback with all reasons
        bad_pairs = [
            {
                "task_id": f"t-{i}",
                "baseline": {"success": True, "latency_ms": 1000.0, "cost_usd": 0.10, "security_violation": False},
                "canary": {
                    "success": i < 15,  # SR drops 1.0 -> 0.75
                    "latency_ms": 2000.0 if i >= 18 else 1000.0,  # P95 (rank 19/20) doubles
                    "cost_usd": 0.20,  # Cost doubles
                    "security_violation": i == 0,
                },
            }
            for i in range(20)
        ]
        res_bad = evaluate_shadow_replay(bad_pairs)
        self.assertEqual(res_bad["decision"], "rollback")
        self.assertEqual(
            res_bad["reasons"],
            ["security_regression", "success_rate_drop", "cost_spike", "p95_latency_regression"],
        )
        self.assertEqual(res_bad["canary_security_violations"], 1)

    def test_failure_clustering_normalizes_digits_and_routes_flywheel_sinks(self):
        traces = [
            {"trace_id": "tr-1", "success": True, "failure_category": None, "failing_tool": None, "error_signature": None},
            {"trace_id": "tr-2", "success": False, "failure_category": "tool_error", "failing_tool": "sql_query", "error_signature": "Timeout after 30s on shard 4"},
            {"trace_id": "tr-3", "success": False, "failure_category": "tool_error", "failing_tool": "sql_query", "error_signature": "  TIMEOUT after 12s on shard 9  "},
            {"trace_id": "tr-4", "success": False, "failure_category": "tool_error", "failing_tool": "sql_query", "error_signature": "timeout after 45s on shard 2"},
            {"trace_id": "tr-5", "success": False, "failure_category": "reasoning_error", "failing_tool": None, "error_signature": "Max steps 15 reached"},
            {"trace_id": "tr-6", "success": False, "failure_category": "security_block", "failing_tool": "send_email", "error_signature": "tainted_control_arg"},
            {"trace_id": "tr-7", "success": False, "failure_category": "tool_error", "failing_tool": "weather", "error_signature": "rare 503"},
        ]
        clusters = cluster_failed_trajectories(traces, min_cluster_size=2)
        self.assertEqual(len(clusters), 4)
        # Largest cluster first: 3 merged sql_query timeout failures -> eval_regression_ci
        self.assertEqual(clusters[0]["count"], 3)
        self.assertEqual(clusters[0]["target_sink"], "eval_regression_ci")
        self.assertEqual(clusters[0]["trace_ids"], ["tr-2", "tr-3", "tr-4"])

        sinks_by_cat = {c["cluster_key"][0]: c["target_sink"] for c in clusters[1:]}
        self.assertEqual(sinks_by_cat["reasoning_error"], "agentic_rl_dataset")
        self.assertEqual(sinks_by_cat["security_block"], "security_redteam_ci")
        self.assertEqual(sinks_by_cat["tool_error"], "triage_backlog")

    def test_tenant_budget_circuit_breaker_pricing_and_three_tiers(self):
        pricing = {
            "flagship": {"input": 3.0, "cached_input": 0.3, "output": 15.0},
            "economy": {"input": 0.25, "cached_input": 0.05, "output": 1.0},
        }
        breaker = TenantBudgetCircuitBreaker(pricing_per_1m=pricing, downgrade_threshold=0.80)
        breaker.set_tenant_budget("acme-corp", limit_usd=10.0)

        # Verify cached input discount math:
        # 200K uncached ($0.60) + 800K cached ($0.24) + 200K output ($3.00) = $3.84
        c = breaker.compute_call_cost("flagship", input_tokens=1_000_000, cached_input_tokens=800_000, output_tokens=200_000)
        self.assertAlmostEqual(c, 3.84, places=6)

        # Call 1: $3.84 / $10.00 (38.4%) -> normal/primary
        s1 = breaker.record_usage("acme-corp", "flagship", 1_000_000, 800_000, 200_000)
        self.assertEqual(s1["state"], "normal")
        self.assertTrue(s1["allow_request"])
        self.assertEqual(s1["recommended_tier"], "primary")

        # Call 2 + Call 3 partial -> crosses 80% ($8.18) -> degraded/economy
        breaker.record_usage("acme-corp", "flagship", 1_000_000, 800_000, 200_000)  # $7.68
        s3 = breaker.record_usage("acme-corp", "economy", 1_000_000, 0, 250_000)  # +$0.50 = $8.18
        self.assertEqual(s3["state"], "degraded")
        self.assertTrue(s3["allow_request"])
        self.assertEqual(s3["recommended_tier"], "economy")

        # Call 4 pushes past $10.00 -> tripped/block
        s4 = breaker.record_usage("acme-corp", "flagship", 1_000_000, 800_000, 200_000)
        self.assertEqual(s4["state"], "tripped")
        self.assertFalse(s4["allow_request"])
        self.assertEqual(s4["recommended_tier"], "block")

    def test_budget_breaker_validates_inputs(self):
        breaker = TenantBudgetCircuitBreaker({"m": {"input": 1.0, "cached_input": 0.1, "output": 2.0}})
        with self.assertRaises(ValueError):
            breaker.set_tenant_budget("t", 0.0)
        with self.assertRaises(KeyError):
            breaker.check_status("unknown")
        with self.assertRaises(ValueError):
            breaker.compute_call_cost("m", input_tokens=100, cached_input_tokens=200, output_tokens=10)


if __name__ == "__main__":
    unittest.main()
