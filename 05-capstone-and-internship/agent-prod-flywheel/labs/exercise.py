"""Kata Exercise: Sticky Canary Router, Shadow Replay, Failure Flywheel & Budget Breaker (`agent-prod-flywheel`).

Run tests:
    python scripts/run-labs.py --node agent-prod-flywheel
"""

from __future__ import annotations

from collections import defaultdict
import hashlib
import math
import re
from typing import Any


class StickyCanaryRouter:
    """Deterministic SHA-256 basis-point (0..10000) sticky canary router for immutable release bundles."""

    def __init__(
        self,
        baseline_bundle: str,
        canary_bundle: str,
        canary_bps: int,
        salt: str = "release-v1",
    ) -> None:
        if not (0 <= canary_bps <= 10000):
            raise ValueError("canary_bps must be within [0, 10000]")
        self.baseline_bundle = baseline_bundle
        self.canary_bundle = canary_bundle
        self.canary_bps = canary_bps
        self.salt = salt

    def route(self, sticky_key: str) -> dict[str, Any]:
        """Deterministically route `sticky_key` (e.g. session_id) to baseline or canary.

        Formula:
            digest = hashlib.sha256(f"{self.salt}:{sticky_key}".encode("utf-8")).hexdigest()
            bucket = int(digest[:8], 16) % 10000
            if bucket < self.canary_bps -> variant="canary", bundle=self.canary_bundle
            else -> variant="baseline", bundle=self.baseline_bundle

        Returns:
            {"variant": str, "bundle": str, "bucket": int}
        """
        # TODO(Kata): Compute deterministic SHA-256 hash bucket and route monolithically.
        raise NotImplementedError("TODO(Kata): implement StickyCanaryRouter.route")


def evaluate_shadow_replay(
    pairs: list[dict[str, Any]],
    max_sr_drop: float = 0.02,
    max_cost_increase_ratio: float = 0.25,
    max_p95_latency_ratio: float = 1.30,
) -> dict[str, Any]:
    """Compare paired baseline vs canary shadow replay runs and decide promote vs rollback.

    Each pair dict:
        {
            "task_id": str,
            "baseline": {"success": bool, "latency_ms": float, "cost_usd": float, "security_violation": bool},
            "canary":   {"success": bool, "latency_ms": float, "cost_usd": float, "security_violation": bool},
        }

    Raises ValueError if `pairs` is empty.

    Guardrails (collect all violated reasons in order):
      1. `canary_security_violations > 0` -> `"security_regression"`
      2. `sr_delta < -max_sr_drop` -> `"success_rate_drop"`
      3. `cost_ratio > 1.0 + max_cost_increase_ratio` -> `"cost_spike"`
      4. `p95_latency_ratio > max_p95_latency_ratio` -> `"p95_latency_regression"`

    Use nearest-rank P95: `sorted_lat[max(0, math.ceil(0.95 * n) - 1)]`.
    `decision` is `"promote"` if `reasons` is empty else `"rollback"`.

    Returns:
        {
            "decision": str,
            "reasons": list[str],
            "baseline_sr": float,
            "canary_sr": float,
            "sr_delta": float,
            "cost_ratio": float,
            "p95_latency_ratio": float,
            "canary_security_violations": int,
        }
    """
    # TODO(Kata): Compute paired SR/cost/P95/security metrics and evaluate rollback guardrails.
    raise NotImplementedError("TODO(Kata): implement evaluate_shadow_replay")


def cluster_failed_trajectories(
    traces: list[dict[str, Any]],
    min_cluster_size: int = 2,
) -> list[dict[str, Any]]:
    """Cluster failed production traces by normalized root-cause signature and route to flywheel sinks.

    Each trace dict:
        {
            "trace_id": str,
            "success": bool,
            "failure_category": str | None,
            "failing_tool": str | None,
            "error_signature": str | None,
        }

    Rules:
      - Skip traces with `success is True`.
      - Normalize `error_signature`: strip, lowercase, replace digit runs `\\d+` with `<N>`,
        collapse whitespace to single space (default `""` if None).
      - Cluster key: `(failure_category or "unknown", failing_tool or "none", normalized_sig)`.
      - `target_sink` per cluster:
          * `"security_redteam_ci"` if `failure_category == "security_block"`
          * `"agentic_rl_dataset"` if `failure_category == "reasoning_error"`
          * `"eval_regression_ci"` if `count >= min_cluster_size`
          * `"triage_backlog"` otherwise
      - Return clusters sorted by `(-count, cluster_key)`.
        Each cluster dict: `{"cluster_key": tuple[str, str, str], "count": int, "trace_ids": list[str], "target_sink": str}`.
    """
    # TODO(Kata): Normalize signatures, group failed traces, route sinks, and sort by frequency.
    raise NotImplementedError("TODO(Kata): implement cluster_failed_trajectories")


class TenantBudgetCircuitBreaker:
    """Multi-tenant FinOps cost meter (with cached-input discount) & 3-tier circuit breaker."""

    def __init__(
        self,
        pricing_per_1m: dict[str, dict[str, float]],
        downgrade_threshold: float = 0.80,
    ) -> None:
        if not (0.0 < downgrade_threshold < 1.0):
            raise ValueError("downgrade_threshold must be in (0, 1)")
        self.pricing_per_1m = dict(pricing_per_1m)
        self.downgrade_threshold = downgrade_threshold
        self._limits: dict[str, float] = {}
        self._spend: dict[str, float] = {}

    def set_tenant_budget(self, tenant_id: str, limit_usd: float) -> None:
        """Configure USD budget limit for `tenant_id` (must be > 0)."""
        # TODO(Kata): Validate positive budget limit and initialize tenant spend if new.
        raise NotImplementedError("TODO(Kata): implement set_tenant_budget")

    def compute_call_cost(
        self,
        model: str,
        input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
    ) -> float:
        """Compute exact USD cost accounting for uncached input, cached input, and output tokens.

        Raises:
          - KeyError if `model` is unknown in `self.pricing_per_1m`.
          - ValueError if any count < 0 or `cached_input_tokens > input_tokens`.
        """
        # TODO(Kata): Compute exact cost using per-1M pricing table.
        raise NotImplementedError("TODO(Kata): implement compute_call_cost")

    def check_status(self, tenant_id: str) -> dict[str, Any]:
        """Evaluate current 3-tier budget breaker state for `tenant_id`.

        Raises KeyError if `tenant_id` has no configured budget.

        Tiers (`utilization = spend / limit_usd`):
          - `utilization >= 1.0` -> state="tripped", allow_request=False, recommended_tier="block"
          - `utilization >= self.downgrade_threshold` -> state="degraded", allow_request=True, recommended_tier="economy"
          - else -> state="normal", allow_request=True, recommended_tier="primary"
        """
        # TODO(Kata): Compute utilization and return 3-tier breaker decision dict.
        raise NotImplementedError("TODO(Kata): implement check_status")

    def record_usage(
        self,
        tenant_id: str,
        model: str,
        input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
    ) -> dict[str, Any]:
        """Record one LLM call's token usage for `tenant_id` and return updated status dict."""
        # TODO(Kata): Validate tenant exists, add computed cost to spend, and return check_status.
        raise NotImplementedError("TODO(Kata): implement record_usage")
