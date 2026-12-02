"""Stage 2 Kata Exercise: OTel-GenAI Nested Span Tracer, Cost Accounting & Waterfall Breakdown.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node otel-tracing
"""

from __future__ import annotations

import contextvars
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Sequence

_CURRENT_TRACE_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar("otel_trace_id", default=None)
_CURRENT_SPAN_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar("otel_span_id", default=None)


@dataclass
class SpanRecord:
    trace_id: str
    span_id: str
    parent_span_id: str | None
    name: str
    start_ms: float
    end_ms: float = 0.0
    status: str = "OK"
    attributes: dict[str, Any] = field(default_factory=dict)

    @property
    def duration_ms(self) -> float:
        return round(max(0.0, self.end_ms - self.start_ms), 3)


def format_traceparent(trace_id: str, span_id: str, *, sampled: bool = True) -> str:
    """Format a W3C traceparent header: '00-<trace_id>-<span_id>-<01|00>'."""
    # TODO(Kata): Format W3C traceparent string.
    raise NotImplementedError("TODO(Kata): implement format_traceparent")


def parse_traceparent(header: str) -> tuple[str, str]:
    """Parse W3C traceparent '00-<32hex>-<16hex>-<2hex>' -> (trace_id, parent_span_id), or raise ValueError."""
    # TODO(Kata): Validate and parse W3C traceparent header.
    raise NotImplementedError("TODO(Kata): implement parse_traceparent")


def compute_llm_cost_summary(
    spans: Sequence[SpanRecord],
    *,
    input_rate_per_1k: float = 0.003,
    cached_rate_per_1k: float = 0.0003,
    output_rate_per_1k: float = 0.015,
) -> dict[str, Any]:
    """Sum gen_ai.usage.{input_tokens, cache_read.input_tokens, output_tokens} across spans.

    Return dict with keys:
        input_tokens, cached_tokens, uncached_input_tokens, output_tokens, cache_hit_rate, total_cost_usd
    """
    # TODO(Kata): Compute cache-aware token and USD cost accounting.
    raise NotImplementedError("TODO(Kata): implement compute_llm_cost_summary")


def build_waterfall(spans: Sequence[SpanRecord], trace_id: str) -> list[dict[str, Any]]:
    """Build a pre-order tree waterfall breakdown for spans belonging to trace_id.

    Each row dict must contain:
        span_id, parent_span_id, name, depth, offset_ms, duration_ms, pct_of_total, status
    """
    # TODO(Kata): Reconstruct parent->child span tree ordered by start_ms with depth & latency pct.
    raise NotImplementedError("TODO(Kata): implement build_waterfall")


class GenAITracer:
    """ContextVars-isolated nested Span tracer supporting W3C traceparent propagation."""

    def __init__(self, clock_ms: Callable[[], float] | None = None) -> None:
        self._clock_ms = clock_ms or (lambda: time.perf_counter() * 1000.0)
        self.spans: list[SpanRecord] = []

    def inject_traceparent(self) -> dict[str, str]:
        """Return {'traceparent': ...} from active ContextVars, or {} when outside any span."""
        # TODO(Kata): Read active trace_id/span_id from ContextVars and format traceparent.
        raise NotImplementedError("TODO(Kata): implement GenAITracer.inject_traceparent")

    @contextmanager
    def span(
        self,
        name: str,
        attributes: dict[str, Any] | None = None,
        *,
        remote_traceparent: str | None = None,
    ) -> Iterator[SpanRecord]:
        """Context manager that creates a nested SpanRecord using ContextVars (or remote_traceparent).

        Requirements:
        1. Inherit trace_id & parent_span_id from ContextVars (or parse remote_traceparent).
        2. Record start_ms/end_ms using self._clock_ms() and append finished SpanRecord to self.spans.
        3. On exception, mark status='ERROR', record error.type & error.message, and re-raise.
        4. Always reset ContextVar tokens in finally to prevent cross-request leakage.
        """
        # TODO(Kata): Implement nested span context manager with ContextVar propagation & error capture.
        raise NotImplementedError("TODO(Kata): implement GenAITracer.span")
