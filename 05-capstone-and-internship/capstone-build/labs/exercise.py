"""Stage 5 Lab (Exercise): End-to-End Mini Agentic Serving Pipeline.

Integrates:
  1. Deterministic prefix compilation (sorted tool schemas -> stable prefix hash)
  2. Prefix-aware + bounded-load anti-hotspot router
  3. Constrained JSON schema guard
  4. Bounded concurrency early-rejection admission controller with leak-proof cleanup

Run:
    python scripts/run-labs.py --node capstone-build
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Sequence


@dataclass
class WorkerState:
    """Simulated inference worker state."""

    worker_id: str
    capacity: int
    active_load: int = 0
    cached_prefixes: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class ServingRequest:
    """Incoming Agentic Serving request."""

    req_id: str
    system_prompt: str
    tools: dict[str, str]
    user_query: str
    required_keys: tuple[str, ...]


@dataclass(frozen=True)
class ServingResponse:
    """Structured pipeline response with routing & admission telemetry."""

    req_id: str
    status: str  # "OK" | "REJECTED_OVERLOAD" | "SCHEMA_ERROR" | "BACKEND_ERROR"
    worker_id: str | None
    prefix_hash: str
    cache_hit: bool
    payload: dict | None
    error: str | None = None


def compile_stable_prefix(system_prompt: str, tools: dict[str, str]) -> tuple[str, str]:
    """Serialize static system prompt + key-sorted tools into `(prefix_text, prefix_hash)`.

    Requirements:
    - Tools MUST be serialized in deterministic sorted-key order (`json.dumps(tools, sort_keys=True)`)
      so equivalent tool dicts with different insertion orders yield identical hashes.
    - `prefix_text = f"[SYS]\\n{system_prompt}\\n[TOOLS]\\n{sorted_tools_json}\\n"`
    - `prefix_hash = sha256(prefix_text.encode("utf-8")).hexdigest()[:16]`
    """
    raise NotImplementedError("TODO: implement deterministic compile_stable_prefix")


class PrefixAwareRouter:
    """Prefix-affinity router with bounded-load anti-hotspot scoring.

    Scoring formula for eligible workers (`w.active_load < w.capacity`):
        hit = 1.0 if prefix_hash in w.cached_prefixes else 0.0
        score(w) = alpha * hit - beta * (w.active_load / w.capacity)

    Pick the eligible worker maximizing `score(w)` (tie-break by lowest `active_load`,
    then lexicographically smallest `worker_id`).
    """

    def __init__(
        self,
        workers: Sequence[WorkerState],
        alpha: float = 1.0,
        beta: float = 1.5,
    ) -> None:
        if not workers:
            raise ValueError("Router requires at least one worker")
        self.workers = list(workers)
        self.alpha = alpha
        self.beta = beta

    def route(self, prefix_hash: str) -> tuple[WorkerState | None, bool]:
        """Select best eligible worker and return `(worker, cache_hit)`.

        If all workers are at capacity (`active_load >= capacity`), return `(None, False)`.
        """
        raise NotImplementedError("TODO: implement anti-hotspot PrefixAwareRouter.route")


def validate_constrained_json(raw_output: str, required_keys: Sequence[str]) -> dict:
    """Parse `raw_output` as a strict JSON object and verify all `required_keys` are present.

    Requirements:
    - Parse via `json.loads(raw_output)`; raise `ValueError` on `JSONDecodeError`.
    - Must be a JSON object (`isinstance(obj, dict)`); raise `ValueError` otherwise.
    - Every key in `required_keys` must exist in `obj` with a non-None value (and if str,
      non-empty after `.strip()`); raise `ValueError` listing missing/empty keys otherwise.
    """
    raise NotImplementedError("TODO: implement strict validate_constrained_json")


BackendFn = Callable[[str, str, str], Awaitable[str]]


class MiniAgenticServingPipeline:
    """Bounded-concurrency Agentic Serving gateway combining routing, admission & JSON guard."""

    def __init__(
        self,
        router: PrefixAwareRouter,
        max_concurrent: int,
        backend_fn: BackendFn,
    ) -> None:
        if max_concurrent <= 0:
            raise ValueError("max_concurrent must be positive")
        self.router = router
        self.max_concurrent = max_concurrent
        self.backend_fn = backend_fn
        self.in_flight = 0

    async def handle_request(self, req: ServingRequest) -> ServingResponse:
        """Process one serving request with early rejection and leak-proof cleanup.

        Requirements:
        1. Compile `(prefix_text, prefix_hash)` via `compile_stable_prefix`.
        2. Early-rejection admission check: if `self.in_flight >= self.max_concurrent`,
           return `ServingResponse(..., status="REJECTED_OVERLOAD", worker_id=None,
           cache_hit=False, payload=None, error="concurrency_limit")`.
        3. Call `worker, hit = self.router.route(prefix_hash)`. If `worker is None`,
           return `ServingResponse(..., status="REJECTED_OVERLOAD", worker_id=None,
           cache_hit=False, payload=None, error="workers_saturated")`.
        4. Increment `self.in_flight += 1` and `worker.active_load += 1`.
        5. Inside `try ... finally` (so slots are ALWAYS released even on cancellation/error!):
           - Invoke `raw = await self.backend_fn(worker.worker_id, full_prompt, prefix_hash)`
             where `full_prompt = f"{prefix_text}[USER]\\n{req.user_query}\\n"`.
           - Add `prefix_hash` to `worker.cached_prefixes` once backend finishes.
           - Validate with `validate_constrained_json(raw, req.required_keys)`:
             - On success -> return `status="OK"`, `payload=parsed`.
             - On `ValueError` -> return `status="SCHEMA_ERROR"`, `error=str(e)`.
           - On any other `Exception` (do NOT swallow `asyncio.CancelledError`!) ->
             return `status="BACKEND_ERROR"`, `error=str(e)`.
        """
        raise NotImplementedError("TODO: implement MiniAgenticServingPipeline.handle_request")
