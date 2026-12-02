"""Stage 2 Lab Reference Solution: Async Supervisor-Worker Multi-Agent Orchestrator."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable


@dataclass(frozen=True)
class TaskBrief:
    subtask_id: str
    objective: str
    timeout_s: float = 1.0
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkerOutcome:
    subtask_id: str
    ok: bool
    summary: str = ""
    artifact_ref: str = ""
    tokens_used: int = 0
    error: str | None = None
    elapsed_ms: float = 0.0


@dataclass
class OrchestrationReport:
    status: str  # "COMPLETED" | "FAILED_BELOW_QUORUM"
    degraded: bool
    total_tokens: int
    max_observed_concurrency: int
    succeeded: list[WorkerOutcome]
    failed: list[WorkerOutcome]


class BudgetExceededError(RuntimeError):
    """Raised when concurrent workers attempt to spend beyond the shared token budget."""


class SharedBudgetPool:
    """Coroutine-safe atomic shared token budget pool across concurrent workers."""

    def __init__(self, max_tokens: int) -> None:
        self.max_tokens = max_tokens
        self.used_tokens = 0
        self._lock = asyncio.Lock()

    async def charge(self, tokens: int) -> None:
        async with self._lock:
            if self.used_tokens + tokens > self.max_tokens:
                raise BudgetExceededError(
                    f"Shared budget exceeded: {self.used_tokens} + {tokens} > {self.max_tokens}"
                )
            self.used_tokens += tokens


WorkerFn = Callable[[TaskBrief, list[str]], Awaitable[tuple[str, int]]]


class SupervisorOrchestrator:
    """Fan-out/Fan-in orchestrator with global Semaphore backpressure, context isolation, and partial-failure resilience."""

    def __init__(
        self,
        worker_fn: WorkerFn,
        *,
        max_concurrency: int = 3,
        token_budget: int = 5000,
        min_quorum: float = 0.6,
    ) -> None:
        self.worker_fn = worker_fn
        self.max_concurrency = max_concurrency
        self.min_quorum = min_quorum
        self._sem = asyncio.Semaphore(max_concurrency)
        self.budget = SharedBudgetPool(token_budget)
        self.artifact_store: dict[str, list[str]] = {}
        self._active = 0
        self._peak = 0

    async def _run_branch(self, brief: TaskBrief) -> WorkerOutcome:
        t0 = time.perf_counter()
        # Isolated per-worker context list — never shared with supervisor or sibling workers
        local_context: list[str] = [f"OBJECTIVE: {brief.objective}"]
        try:
            async with asyncio.timeout(brief.timeout_s):
                async with self._sem:
                    self._active += 1
                    self._peak = max(self._peak, self._active)
                    try:
                        summary, tokens = await self.worker_fn(brief, local_context)
                    finally:
                        self._active -= 1
                await self.budget.charge(tokens)
            ref = f"artifact://{brief.subtask_id}"
            self.artifact_store[ref] = list(local_context)
            return WorkerOutcome(
                subtask_id=brief.subtask_id,
                ok=True,
                summary=summary,
                artifact_ref=ref,
                tokens_used=tokens,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )
        except TimeoutError:
            return WorkerOutcome(
                subtask_id=brief.subtask_id,
                ok=False,
                error=f"Timeout after {brief.timeout_s}s",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )
        except Exception as exc:
            return WorkerOutcome(
                subtask_id=brief.subtask_id,
                ok=False,
                error=f"{type(exc).__name__}: {exc}",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

    async def run(self, briefs: list[TaskBrief]) -> OrchestrationReport:
        self._active = 0
        self._peak = 0
        outcomes = await asyncio.gather(*(self._run_branch(b) for b in briefs))
        succeeded = [o for o in outcomes if o.ok]
        failed = [o for o in outcomes if not o.ok]
        ratio = len(succeeded) / max(1, len(briefs))
        status = "COMPLETED" if ratio >= self.min_quorum else "FAILED_BELOW_QUORUM"
        return OrchestrationReport(
            status=status,
            degraded=len(failed) > 0,
            total_tokens=self.budget.used_tokens,
            max_observed_concurrency=self._peak,
            succeeded=succeeded,
            failed=failed,
        )
