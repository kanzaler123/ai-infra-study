"""Stage 1 Kata Exercise: Zero-Trust ToolGateway (Risk Tiers, HITL, TokenBucket, CircuitBreaker, Redactor).

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node tool-gateway
"""

from __future__ import annotations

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


def classify_risk(tool_name: str, declared_tier: RiskTier | None = None) -> RiskTier:
    """Classify tool_name into READ / WRITE / DANGEROUS.

    Requirements:
    1. Escalate to DANGEROUS if name contains dangerous keywords (delete, drop, rm, exec, shell, charge, transfer, destroy),
       even if declared_tier was lower.
    2. Otherwise honor declared_tier if provided.
    3. Otherwise classify prefixes (get_/read_/list_/search_/query_/fetch_ -> READ; write_/update_/create_/edit_ -> WRITE;
       default unknown -> WRITE).
    """
    # TODO(Kata): Implement safety-first risk classification.
    raise NotImplementedError("TODO(Kata): implement classify_risk")


def redact_secrets(text: str) -> str:
    """Replace sensitive credentials (sk-..., AKIA..., Bearer tokens, api_key/secret/password/token assignments)
    with '[REDACTED]'.
    """
    # TODO(Kata): Implement regex-based secret redaction.
    raise NotImplementedError("TODO(Kata): implement redact_secrets")


class TokenBucket:
    """O(1) Token Bucket rate limiter supporting burst capacity and refill_rate tokens/sec."""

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
        """Refill tokens based on elapsed time from self._clock(); consume cost if available.

        Returns (True, 0.0) when allowed, or (False, retry_after_seconds) when rate-limited.
        """
        # TODO(Kata): Implement TokenBucket.try_acquire.
        raise NotImplementedError("TODO(Kata): implement TokenBucket.try_acquire")


class SlidingWindowCircuitBreaker:
    """Three-state circuit breaker counting failures within a sliding window of window_s seconds."""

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

    def allow_request(self) -> bool:
        """CLOSED -> True; OPEN -> transition to HALF_OPEN after recovery_timeout_s allowing 1 probe;
        HALF_OPEN -> allow only 1 in-flight probe.
        """
        # TODO(Kata): Implement circuit breaker admission logic.
        raise NotImplementedError("TODO(Kata): implement SlidingWindowCircuitBreaker.allow_request")

    def record_success(self) -> None:
        """Reset failures and transition back to CLOSED."""
        # TODO(Kata): Implement record_success.
        raise NotImplementedError("TODO(Kata): implement SlidingWindowCircuitBreaker.record_success")

    def record_failure(self) -> None:
        """Prune timestamps older than window_s, append failure; trip OPEN if count >= failure_threshold
        or if currently HALF_OPEN.
        """
        # TODO(Kata): Implement sliding-window failure tracking and OPEN trip logic.
        raise NotImplementedError("TODO(Kata): implement SlidingWindowCircuitBreaker.record_failure")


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
        """Run tool through gateway guardrails in strict order:
        1. Unknown tool -> {'ok': False, 'code': 'UNKNOWN_TOOL', ...}
        2. DANGEROUS tier -> require approval_hook(...) == True (missing hook => denied, code='APPROVAL_DENIED')
        3. Circuit breaker -> code='CIRCUIT_OPEN'
        4. Token bucket -> code='RATE_LIMITED' with 'retry_after_s'
        5. Execute fn(args) -> record_success/record_failure, apply redact_secrets on output/error, log to audit_log.
        """
        # TODO(Kata): Implement the full ToolGateway execution pipeline.
        raise NotImplementedError("TODO(Kata): implement ToolGateway.execute")
