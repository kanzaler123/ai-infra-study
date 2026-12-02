"""Stage 1 Kata Exercise: Minimal Agent Harness (FSM + BudgetGuard + ToolRegistry + EventStream).

Implement the TODO(Kata) methods below, then verify with:
    python scripts/run-labs.py --node minimal-harness
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class HarnessState(str, Enum):
    INIT = "INIT"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass(frozen=True)
class BudgetConfig:
    max_steps: int = 8
    max_tokens: int = 4000
    max_cost_usd: float = 1.0


@dataclass(frozen=True)
class LLMTurn:
    content: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0


@dataclass(frozen=True)
class HarnessEvent:
    kind: str
    step: int
    state: HarnessState
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class HarnessResult:
    final_state: HarnessState
    answer: str
    steps: int
    total_tokens: int
    total_cost_usd: float
    error: str | None = None
    events: list[HarnessEvent] = field(default_factory=list)


class ToolRegistry:
    """Deterministic tool registry with sorted tool discovery and isolated exception handling."""

    def __init__(self) -> None:
        self._tools: dict[str, tuple[str, Callable[[dict[str, Any]], str]]] = {}

    def register(self, name: str, fn: Callable[[dict[str, Any]], str], description: str = "") -> None:
        self._tools[name] = (description, fn)

    def list_names(self) -> list[str]:
        """Return registered tool names sorted lexicographically (for Prefix Cache determinism)."""
        # TODO(Kata): Return sorted list of registered tool names.
        raise NotImplementedError("TODO(Kata): implement ToolRegistry.list_names")

    def invoke(self, name: str, args: dict[str, Any]) -> tuple[bool, str]:
        """Invoke a registered tool safely.

        Return (True, str(output)) on success, or (False, '[ERROR] ...') on unknown tool / exception.
        """
        # TODO(Kata): Implement safe tool invocation returning (ok, output_str).
        raise NotImplementedError("TODO(Kata): implement ToolRegistry.invoke")


class BudgetGuard:
    """Tracks cumulative token/cost usage and enforces step, token, and dollar ceilings."""

    def __init__(self, config: BudgetConfig | None = None) -> None:
        self.config = config or BudgetConfig()
        self.total_tokens = 0
        self.total_cost_usd = 0.0

    def record_usage(self, prompt_tokens: int, completion_tokens: int, cost_usd: float) -> None:
        """Accumulate prompt+completion tokens and cost_usd."""
        # TODO(Kata): Update self.total_tokens and self.total_cost_usd.
        raise NotImplementedError("TODO(Kata): implement BudgetGuard.record_usage")

    def check(self, step: int) -> str | None:
        """Return a violation reason string if step > max_steps, total_tokens > max_tokens,
        or total_cost_usd > max_cost_usd; otherwise return None.
        """
        # TODO(Kata): Implement budget guardrail checks.
        raise NotImplementedError("TODO(Kata): implement BudgetGuard.check")


class MinimalAgentHarness:
    """End-to-end minimal Agent Harness wiring FSM, BudgetGuard, ToolRegistry, and EventStream callback."""

    def __init__(
        self,
        llm_fn: Callable[[list[dict[str, Any]], list[str]], LLMTurn],
        registry: ToolRegistry,
        *,
        budget: BudgetConfig | None = None,
        on_event: Callable[[HarnessEvent], None] | None = None,
    ) -> None:
        self.llm_fn = llm_fn
        self.registry = registry
        self.budget_config = budget or BudgetConfig()
        self.on_event = on_event

    def run(self, goal: str) -> HarnessResult:
        """Drive the end-to-end Harness loop:
        1. Emit 'run_started', check budget before and after each llm_fn(messages, sorted_tool_names).
        2. Transition INIT -> PLANNING -> EXECUTING -> PLANNING ... -> COMPLETED (or FAILED on budget violation).
        3. Invoke each tool_call via registry.invoke, append {'role':'tool','tool_call_id':...,'content':...},
           and emit 'tool_executed' events to both result.events and self.on_event.
        4. Emit 'budget_exceeded' on budget breach and 'run_finished' on exit.
        """
        # TODO(Kata): Implement the integrated MinimalAgentHarness.run loop.
        raise NotImplementedError("TODO(Kata): implement MinimalAgentHarness.run")
