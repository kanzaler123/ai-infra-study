"""Stage 1 Lab Reference Solution: Zero-Trust ToolGateway (Risk Tiers, HITL, TokenBucket, CircuitBreaker, Redactor)."""

from __future__ import annotations

import re
import time
from collections import deque
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable


class RiskTier(str, Enum):
    READ = "READ"
    WRITE = "WRITE"
    DANGEROUS = "DANGEROUS"


class BreakerState(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


_DANGEROUS_KEYWORDS = ("delete", "drop", "rm", "exec", "shell", "charge", "transfer", "destroy")
_READ_PREFIXES = ("get_", "read_", "list_", "search_", "query_", "fetch_")
_WRITE_PREFIXES = ("write_", "update_", "create_", "edit_", "put_", "patch_")

_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"(?i)Bearer\s+[A-Za-z0-9._-]{10,}"),
    re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"]?[^\s'\",;]+"),
]


def classify_risk(tool_name: str, declared_tier: RiskTier | None = None) -> RiskTier:
    """Classify a tool into READ / WRITE / DANGEROUS with safety-first escalation."""
    low = tool_name.lower()
    if any(kw in low for kw in _DANGEROUS_KEYWORDS):
        return RiskTier.DANGEROUS
    if declared_tier is not None:
        return declared_tier
    if low.startswith(_READ_PREFIXES):
        return RiskTier.READ
    if low.startswith(_WRITE_PREFIXES):
        return RiskTier.WRITE
    return RiskTier.WRITE


def redact_secrets(text: str) -> str:
    """Mask API keys, AWS access keys, Bearer tokens, and key=secret pairs before entering LLM context."""
    redacted = text
    for pat in _SECRET_PATTERNS:
        redacted = pat.sub("[REDACTED]", redacted)
    return redacted


class TokenBucket:
    """O(1) Token Bucket rate limiter supporting controlled burst capacity and steady refill."""

    def __init__(
        self,
        capacity: float,
        refill_rate: float,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate)
        self._clock = clock
        self.tokens = float(capacity)
        self._last_refill = clock()

    def try_acquire(self, cost: float = 1.0) -> tuple[bool, float]:
        now = self._clock()
        elapsed = max(0.0, now - self._last_refill)
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self._last_refill = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True, 0.0
        wait_s = (cost - self.tokens) / self.refill_rate if self.refill_rate > 0 else float("inf")
        return False, round(wait_s, 4)


class SlidingWindowCircuitBreaker:
    """Three-state circuit breaker using a sliding time window for failure counting."""

    def __init__(
        self,
        failure_threshold: int = 3,
        window_s: float = 10.0,
        recovery_timeout_s: float = 5.0,
        *,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.failure_threshold = failure_threshold
        self.window_s = window_s
        self.recovery_timeout_s = recovery_timeout_s
        self._clock = clock
        self.state = BreakerState.CLOSED
        self._failures: deque[float] = deque()
        self._opened_at = 0.0
        self._probe_in_flight = False

    def _prune(self, now: float) -> None:
        cutoff = now - self.window_s
        while self._failures and self._failures[0] < cutoff:
            self._failures.popleft()

    def allow_request(self) -> bool:
        now = self._clock()
        if self.state == BreakerState.CLOSED:
            return True
        if self.state == BreakerState.OPEN:
            if now - self._opened_at >= self.recovery_timeout_s:
                self.state = BreakerState.HALF_OPEN
                self._probe_in_flight = True
                return True
            return False
        # HALF_OPEN: allow only a single probe in flight
        if not self._probe_in_flight:
            self._probe_in_flight = True
            return True
        return False

    def record_success(self) -> None:
        self._failures.clear()
        self._probe_in_flight = False
        self.state = BreakerState.CLOSED

    def record_failure(self) -> None:
        now = self._clock()
        self._probe_in_flight = False
        if self.state == BreakerState.HALF_OPEN:
            self.state = BreakerState.OPEN
            self._opened_at = now
            return
        self._prune(now)
        self._failures.append(now)
        if len(self._failures) >= self.failure_threshold:
            self.state = BreakerState.OPEN
            self._opened_at = now


@dataclass
class _RegisteredTool:
    name: str
    fn: Callable[[dict[str, Any]], str]
    risk: RiskTier
    bucket: TokenBucket
    breaker: SlidingWindowCircuitBreaker


class ToolGateway:
    """Central zero-trust execution gateway enforcing risk/HITL, breaker, rate limit, redaction & audit."""

    def __init__(
        self,
        *,
        approval_hook: Callable[[str, dict[str, Any], RiskTier], bool] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.approval_hook = approval_hook
        self._clock = clock
        self._tools: dict[str, _RegisteredTool] = {}
        self.audit_log: list[dict[str, Any]] = []

    def register(
        self,
        name: str,
        fn: Callable[[dict[str, Any]], str],
        *,
        risk: RiskTier | None = None,
        capacity: float = 5.0,
        refill_rate: float = 1.0,
        failure_threshold: int = 3,
        window_s: float = 10.0,
        recovery_timeout_s: float = 5.0,
    ) -> RiskTier:
        resolved_risk = classify_risk(name, risk)
        self._tools[name] = _RegisteredTool(
            name=name,
            fn=fn,
            risk=resolved_risk,
            bucket=TokenBucket(capacity, refill_rate, clock=self._clock),
            breaker=SlidingWindowCircuitBreaker(failure_threshold, window_s, recovery_timeout_s, clock=self._clock),
        )
        return resolved_risk

    def execute(self, tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        spec = self._tools.get(tool_name)
        if spec is None:
            self.audit_log.append({"tool": tool_name, "decision": "UNKNOWN_TOOL"})
            return {"ok": False, "code": "UNKNOWN_TOOL", "output": f"Unknown tool: {tool_name}"}

        if spec.risk == RiskTier.DANGEROUS:
            approved = False if self.approval_hook is None else bool(self.approval_hook(tool_name, args, spec.risk))
            self.audit_log.append(
                {"tool": tool_name, "risk": spec.risk.value, "decision": "APPROVED" if approved else "DENIED"}
            )
            if not approved:
                return {"ok": False, "code": "APPROVAL_DENIED", "output": f"Human approval denied for {tool_name}"}

        if not spec.breaker.allow_request():
            self.audit_log.append({"tool": tool_name, "risk": spec.risk.value, "decision": "CIRCUIT_OPEN"})
            return {"ok": False, "code": "CIRCUIT_OPEN", "output": f"Circuit breaker OPEN for {tool_name}"}

        allowed, retry_after = spec.bucket.try_acquire()
        if not allowed:
            self.audit_log.append({"tool": tool_name, "risk": spec.risk.value, "decision": "RATE_LIMITED"})
            return {"ok": False, "code": "RATE_LIMITED", "retry_after_s": retry_after, "output": "Rate limited"}

        try:
            raw_out = str(spec.fn(args))
            spec.breaker.record_success()
            safe_out = redact_secrets(raw_out)
            self.audit_log.append({"tool": tool_name, "risk": spec.risk.value, "decision": "EXECUTED_OK"})
            return {"ok": True, "code": "OK", "output": safe_out}
        except Exception as exc:
            spec.breaker.record_failure()
            safe_err = redact_secrets(f"{type(exc).__name__}: {exc}")
            self.audit_log.append({"tool": tool_name, "risk": spec.risk.value, "decision": "EXECUTION_ERROR"})
            return {"ok": False, "code": "EXECUTION_ERROR", "output": safe_err}
