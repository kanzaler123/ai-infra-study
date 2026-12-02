"""Stage 2 Lab Reference Solution: OTel-GenAI Nested Span Tracer, Cost Accounting & Waterfall Breakdown."""

from __future__ import annotations

import contextvars
import re
import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Iterator, Sequence

_CURRENT_TRACE_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar("otel_trace_id", default=None)
_CURRENT_SPAN_ID: contextvars.ContextVar[str | None] = contextvars.ContextVar("otel_span_id", default=None)
_TRACEPARENT_RE = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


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
    """Format a W3C traceparent header: 00-<32hex trace_id>-<16hex span_id>-<flags>."""
    flags = "01" if sampled else "00"
    return f"00-{trace_id}-{span_id}-{flags}"


def parse_traceparent(header: str) -> tuple[str, str]:
    """Parse W3C traceparent header and return (trace_id, parent_span_id) or raise ValueError."""
    m = _TRACEPARENT_RE.match(header.strip().lower())
    if not m:
        raise ValueError(f"Invalid W3C traceparent header: {header!r}")
    return m.group(1), m.group(2)


def compute_llm_cost_summary(
    spans: Sequence[SpanRecord],
    *,
    input_rate_per_1k: float = 0.003,
    cached_rate_per_1k: float = 0.0003,
    output_rate_per_1k: float = 0.015,
) -> dict[str, Any]:
    """Aggregate OTel GenAI token counts, prefix cache hit rate, and cache-aware dollar cost."""
    total_in = 0
    total_cached = 0
    total_out = 0
    for sp in spans:
        attrs = sp.attributes
        inp = int(attrs.get("gen_ai.usage.input_tokens", 0))
        cached = min(inp, int(attrs.get("gen_ai.usage.cache_read.input_tokens", 0)))
        out = int(attrs.get("gen_ai.usage.output_tokens", 0))
        total_in += inp
        total_cached += cached
        total_out += out

    uncached_in = max(0, total_in - total_cached)
    hit_rate = round(total_cached / total_in, 4) if total_in > 0 else 0.0
    cost = (
        (uncached_in / 1000.0) * input_rate_per_1k
        + (total_cached / 1000.0) * cached_rate_per_1k
        + (total_out / 1000.0) * output_rate_per_1k
    )
    return {
        "input_tokens": total_in,
        "cached_tokens": total_cached,
        "uncached_input_tokens": uncached_in,
        "output_tokens": total_out,
        "cache_hit_rate": hit_rate,
        "total_cost_usd": round(cost, 6),
    }


def build_waterfall(spans: Sequence[SpanRecord], trace_id: str) -> list[dict[str, Any]]:
    """Build a pre-order nested waterfall latency breakdown for a single trace_id."""
    trace_spans = [s for s in spans if s.trace_id == trace_id]
    if not trace_spans:
        return []
    t0 = min(s.start_ms for s in trace_spans)
    total = max(s.end_ms for s in trace_spans) - t0
    denom = total if total > 0 else 1.0

    ids = {s.span_id for s in trace_spans}
    children: dict[str | None, list[SpanRecord]] = {}
    for s in trace_spans:
        parent_key = s.parent_span_id if s.parent_span_id in ids else None
        children.setdefault(parent_key, []).append(s)

    rows: list[dict[str, Any]] = []

    def walk(pid: str | None, depth: int) -> None:
        for sp in sorted(children.get(pid, []), key=lambda x: (x.start_ms, x.span_id)):
            dur = sp.duration_ms
            rows.append(
                {
                    "span_id": sp.span_id,
                    "parent_span_id": sp.parent_span_id,
                    "name": sp.name,
                    "depth": depth,
                    "offset_ms": round(max(0.0, sp.start_ms - t0), 3),
                    "duration_ms": dur,
                    "pct_of_total": round((dur / denom) * 100.0, 2),
                    "status": sp.status,
                }
            )
            walk(sp.span_id, depth + 1)

    walk(None, 0)
    return rows


class GenAITracer:
    """ContextVars-isolated nested Span tracer supporting W3C traceparent propagation."""

    def __init__(self, clock_ms: Callable[[], float] | None = None) -> None:
        self._clock_ms = clock_ms or (lambda: time.perf_counter() * 1000.0)
        self.spans: list[SpanRecord] = []

    def inject_traceparent(self) -> dict[str, str]:
        tid = _CURRENT_TRACE_ID.get()
        sid = _CURRENT_SPAN_ID.get()
        if tid and sid:
            return {"traceparent": format_traceparent(tid, sid)}
        return {}

    @contextmanager
    def span(
        self,
        name: str,
        attributes: dict[str, Any] | None = None,
        *,
        remote_traceparent: str | None = None,
    ) -> Iterator[SpanRecord]:
        if remote_traceparent is not None:
            trace_id, parent_id = parse_traceparent(remote_traceparent)
        else:
            trace_id = _CURRENT_TRACE_ID.get() or secrets.token_hex(16)
            parent_id = _CURRENT_SPAN_ID.get()

        rec = SpanRecord(
            trace_id=trace_id,
            span_id=secrets.token_hex(8),
            parent_span_id=parent_id,
            name=name,
            start_ms=self._clock_ms(),
            attributes=dict(attributes or {}),
        )
        tok_t = _CURRENT_TRACE_ID.set(trace_id)
        tok_s = _CURRENT_SPAN_ID.set(rec.span_id)
        try:
            yield rec
        except Exception as exc:
            rec.status = "ERROR"
            rec.attributes["error.type"] = type(exc).__name__
            rec.attributes["error.message"] = str(exc)
            raise
        finally:
            rec.end_ms = self._clock_ms()
            _CURRENT_TRACE_ID.reset(tok_t)
            _CURRENT_SPAN_ID.reset(tok_s)
            self.spans.append(rec)
