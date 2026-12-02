"""Stage 5 Lab (Solution): End-to-End Mini Agentic Serving Pipeline."""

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
    status: str
    worker_id: str | None
    prefix_hash: str
    cache_hit: bool
    payload: dict | None
    error: str | None = None


def compile_stable_prefix(system_prompt: str, tools: dict[str, str]) -> tuple[str, str]:
    sorted_tools_json = json.dumps(tools, sort_keys=True, ensure_ascii=False)
    prefix_text = f"[SYS]\n{system_prompt}\n[TOOLS]\n{sorted_tools_json}\n"
    prefix_hash = hashlib.sha256(prefix_text.encode("utf-8")).hexdigest()[:16]
    return prefix_text, prefix_hash


class PrefixAwareRouter:
    """Prefix-affinity router with bounded-load anti-hotspot scoring."""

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
        eligible = [w for w in self.workers if w.active_load < w.capacity]
        if not eligible:
            return None, False

        def key_fn(w: WorkerState) -> tuple[float, int, str]:
            hit = 1.0 if prefix_hash in w.cached_prefixes else 0.0
            score = self.alpha * hit - self.beta * (w.active_load / w.capacity)
            # We want highest score, then lowest active_load, then smallest worker_id
            return (-score, w.active_load, w.worker_id)

        best = min(eligible, key=key_fn)
        return best, (prefix_hash in best.cached_prefixes)


def validate_constrained_json(raw_output: str, required_keys: Sequence[str]) -> dict:
    try:
        parsed = json.loads(raw_output)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("Constrained output must be a JSON object")
    missing = [
        k
        for k in required_keys
        if k not in parsed
        or parsed[k] is None
        or (isinstance(parsed[k], str) and not parsed[k].strip())
    ]
    if missing:
        raise ValueError(f"Missing or empty required keys: {missing}")
    return parsed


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
        prefix_text, prefix_hash = compile_stable_prefix(req.system_prompt, req.tools)
        if self.in_flight >= self.max_concurrent:
            return ServingResponse(
                req_id=req.req_id,
                status="REJECTED_OVERLOAD",
                worker_id=None,
                prefix_hash=prefix_hash,
                cache_hit=False,
                payload=None,
                error="concurrency_limit",
            )
        worker, hit = self.router.route(prefix_hash)
        if worker is None:
            return ServingResponse(
                req_id=req.req_id,
                status="REJECTED_OVERLOAD",
                worker_id=None,
                prefix_hash=prefix_hash,
                cache_hit=False,
                payload=None,
                error="workers_saturated",
            )

        self.in_flight += 1
        worker.active_load += 1
        full_prompt = f"{prefix_text}[USER]\n{req.user_query}\n"
        try:
            raw = await self.backend_fn(worker.worker_id, full_prompt, prefix_hash)
            worker.cached_prefixes.add(prefix_hash)
            try:
                payload = validate_constrained_json(raw, req.required_keys)
            except ValueError as exc:
                return ServingResponse(
                    req_id=req.req_id,
                    status="SCHEMA_ERROR",
                    worker_id=worker.worker_id,
                    prefix_hash=prefix_hash,
                    cache_hit=hit,
                    payload=None,
                    error=str(exc),
                )
            return ServingResponse(
                req_id=req.req_id,
                status="OK",
                worker_id=worker.worker_id,
                prefix_hash=prefix_hash,
                cache_hit=hit,
                payload=payload,
            )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            return ServingResponse(
                req_id=req.req_id,
                status="BACKEND_ERROR",
                worker_id=worker.worker_id,
                prefix_hash=prefix_hash,
                cache_hit=hit,
                payload=None,
                error=str(exc),
            )
        finally:
            worker.active_load -= 1
            self.in_flight -= 1
