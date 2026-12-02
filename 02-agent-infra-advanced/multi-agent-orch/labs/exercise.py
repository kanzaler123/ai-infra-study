"""Stage 2 Kata Exercise: Async Supervisor-Worker Multi-Agent Orchestrator.

Implement the TODO(Kata) methods below, then verify with:
    python scripts/run-labs.py --node multi-agent-orch
"""

from __future__ import annotations

import asyncio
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
        """Atomically check and add tokens under self._lock; raise BudgetExceededError if over max_tokens."""
        # TODO(Kata): Implement coroutine-safe shared budget charging.
        raise NotImplementedError("TODO(Kata): implement SharedBudgetPool.charge")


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

    async def run(self, briefs: list[TaskBrief]) -> OrchestrationReport:
        """Fan out all briefs concurrently and collect into an OrchestrationReport.

        Requirements:
        1. Enforce global max_concurrency via self._sem and track max_observed_concurrency.
        2. Give every worker a fresh isolated local_context list and persist it in self.artifact_store[ref] on success.
        3. Enforce per-branch brief.timeout_s via asyncio.timeout without cancelling healthy siblings.
        4. Charge worker token usage against self.budget; isolate TimeoutError/BudgetExceededError/Exception into failed outcomes.
        5. Compute status='COMPLETED' when len(succeeded)/len(briefs) >= min_quorum else 'FAILED_BELOW_QUORUM',
           and set degraded=(len(failed) > 0).
        """
        # TODO(Kata): Implement fan-out/fan-in orchestration with Semaphore, isolation, timeout & quorum.
        raise NotImplementedError("TODO(Kata): implement SupervisorOrchestrator.run")
