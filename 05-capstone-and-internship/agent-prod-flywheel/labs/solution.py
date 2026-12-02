"""Reference Solution: Sticky Canary Router, Shadow Replay, Failure Flywheel & Budget Breaker (`agent-prod-flywheel`)."""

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
        digest = hashlib.sha256(f"{self.salt}:{sticky_key}".encode("utf-8")).hexdigest()
        bucket = int(digest[:8], 16) % 10000
        if bucket < self.canary_bps:
            return {"variant": "canary", "bundle": self.canary_bundle, "bucket": bucket}
        return {"variant": "baseline", "bundle": self.baseline_bundle, "bucket": bucket}


def _nearest_rank_p95(values: list[float]) -> float:
    ordered = sorted(values)
    idx = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return float(ordered[idx])


def evaluate_shadow_replay(
    pairs: list[dict[str, Any]],
    max_sr_drop: float = 0.02,
    max_cost_increase_ratio: float = 0.25,
    max_p95_latency_ratio: float = 1.30,
) -> dict[str, Any]:
    if not pairs:
        raise ValueError("pairs must be non-empty")

    n = len(pairs)
    base_sr = sum(1 for p in pairs if bool(p["baseline"]["success"])) / n
    can_sr = sum(1 for p in pairs if bool(p["canary"]["success"])) / n
    sr_delta = can_sr - base_sr

    base_avg_cost = sum(float(p["baseline"]["cost_usd"]) for p in pairs) / n
    can_avg_cost = sum(float(p["canary"]["cost_usd"]) for p in pairs) / n
    cost_ratio = (can_avg_cost / base_avg_cost) if base_avg_cost > 0 else (1.0 if can_avg_cost == 0 else float("inf"))

    base_p95 = _nearest_rank_p95([float(p["baseline"]["latency_ms"]) for p in pairs])
    can_p95 = _nearest_rank_p95([float(p["canary"]["latency_ms"]) for p in pairs])
    p95_ratio = (can_p95 / base_p95) if base_p95 > 0 else 1.0

    sec_violations = sum(1 for p in pairs if bool(p["canary"].get("security_violation", False)))

    reasons: list[str] = []
    if sec_violations > 0:
        reasons.append("security_regression")
    if sr_delta < -max_sr_drop:
        reasons.append("success_rate_drop")
    if cost_ratio > 1.0 + max_cost_increase_ratio:
        reasons.append("cost_spike")
    if p95_ratio > max_p95_latency_ratio:
        reasons.append("p95_latency_regression")

    return {
        "decision": "promote" if not reasons else "rollback",
        "reasons": reasons,
        "baseline_sr": base_sr,
        "canary_sr": can_sr,
        "sr_delta": sr_delta,
        "cost_ratio": cost_ratio,
        "p95_latency_ratio": p95_ratio,
        "canary_security_violations": sec_violations,
    }


def _normalize_sig(sig: str | None) -> str:
    if not sig:
        return ""
    cleaned = re.sub(r"\d+", "<N>", sig.strip().lower())
    return re.sub(r"\s+", " ", cleaned)


def cluster_failed_trajectories(
    traces: list[dict[str, Any]],
    min_cluster_size: int = 2,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for tr in traces:
        if bool(tr.get("success", False)):
            continue
        cat = str(tr.get("failure_category") or "unknown")
        tool = str(tr.get("failing_tool") or "none")
        sig = _normalize_sig(tr.get("error_signature"))
        grouped[(cat, tool, sig)].append(str(tr["trace_id"]))

    clusters: list[dict[str, Any]] = []
    for key, trace_ids in grouped.items():
        cat = key[0]
        count = len(trace_ids)
        if cat == "security_block":
            sink = "security_redteam_ci"
        elif cat == "reasoning_error":
            sink = "agentic_rl_dataset"
        elif count >= min_cluster_size:
            sink = "eval_regression_ci"
        else:
            sink = "triage_backlog"
        clusters.append(
            {
                "cluster_key": key,
                "count": count,
                "trace_ids": trace_ids,
                "target_sink": sink,
            }
        )

    clusters.sort(key=lambda c: (-c["count"], c["cluster_key"]))
    return clusters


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
        if limit_usd <= 0:
            raise ValueError("limit_usd must be > 0")
        self._limits[tenant_id] = float(limit_usd)
        self._spend.setdefault(tenant_id, 0.0)

    def compute_call_cost(
        self,
        model: str,
        input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
    ) -> float:
        if model not in self.pricing_per_1m:
            raise KeyError(f"unknown model pricing: {model}")
        if input_tokens < 0 or cached_input_tokens < 0 or output_tokens < 0:
            raise ValueError("token counts must be non-negative")
        if cached_input_tokens > input_tokens:
            raise ValueError("cached_input_tokens cannot exceed input_tokens")
        p = self.pricing_per_1m[model]
        uncached = input_tokens - cached_input_tokens
        return (
            uncached * float(p["input"])
            + cached_input_tokens * float(p["cached_input"])
            + output_tokens * float(p["output"])
        ) / 1_000_000.0

    def check_status(self, tenant_id: str) -> dict[str, Any]:
        if tenant_id not in self._limits:
            raise KeyError(f"budget not configured for tenant: {tenant_id}")
        limit = self._limits[tenant_id]
        spend = self._spend[tenant_id]
        util = spend / limit
        if util >= 1.0:
            state, allow, tier = "tripped", False, "block"
        elif util >= self.downgrade_threshold:
            state, allow, tier = "degraded", True, "economy"
        else:
            state, allow, tier = "normal", True, "primary"
        return {
            "tenant_id": tenant_id,
            "spend_usd": round(spend, 6),
            "limit_usd": limit,
            "utilization": util,
            "state": state,
            "allow_request": allow,
            "recommended_tier": tier,
        }

    def record_usage(
        self,
        tenant_id: str,
        model: str,
        input_tokens: int,
        cached_input_tokens: int,
        output_tokens: int,
    ) -> dict[str, Any]:
        if tenant_id not in self._limits:
            raise KeyError(f"budget not configured for tenant: {tenant_id}")
        cost = self.compute_call_cost(model, input_tokens, cached_input_tokens, output_tokens)
        self._spend[tenant_id] += cost
        return self.check_status(tenant_id)
