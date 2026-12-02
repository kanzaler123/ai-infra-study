"""Stage 1 Lab Reference Solution: Minimal Agent Harness (FSM + BudgetGuard + ToolRegistry + EventStream)."""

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
        return sorted(self._tools.keys())

    def invoke(self, name: str, args: dict[str, Any]) -> tuple[bool, str]:
        entry = self._tools.get(name)
        if entry is None:
            return False, f"[ERROR] unknown tool: {name}"
        _, fn = entry
        try:
            return True, str(fn(args))
        except Exception as exc:
            return False, f"[ERROR] {type(exc).__name__}: {exc}"


class BudgetGuard:
    """Tracks cumulative token/cost usage and enforces step, token, and dollar ceilings."""

    def __init__(self, config: BudgetConfig | None = None) -> None:
        self.config = config or BudgetConfig()
        self.total_tokens = 0
        self.total_cost_usd = 0.0

    def record_usage(self, prompt_tokens: int, completion_tokens: int, cost_usd: float) -> None:
        self.total_tokens += max(0, prompt_tokens) + max(0, completion_tokens)
        self.total_cost_usd = round(self.total_cost_usd + max(0.0, cost_usd), 6)

    def check(self, step: int) -> str | None:
        if step > self.config.max_steps:
            return f"max_steps_exceeded ({step} > {self.config.max_steps})"
        if self.total_tokens > self.config.max_tokens:
            return f"max_tokens_exceeded ({self.total_tokens} > {self.config.max_tokens})"
        if self.total_cost_usd > self.config.max_cost_usd:
            return f"max_cost_exceeded ({self.total_cost_usd} > {self.config.max_cost_usd})"
        return None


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
        guard = BudgetGuard(self.budget_config)
        events: list[HarnessEvent] = []
        messages: list[dict[str, Any]] = [{"role": "user", "content": goal}]
        tool_names = self.registry.list_names()
        state = HarnessState.INIT
        step = 0

        def emit(kind: str, payload: dict[str, Any] | None = None) -> None:
            ev = HarnessEvent(kind=kind, step=step, state=state, payload=payload or {})
            events.append(ev)
            if self.on_event is not None:
                self.on_event(ev)

        def transition(new_state: HarnessState, **payload: Any) -> None:
            nonlocal state
            state = new_state
            emit("state_changed", {"to": new_state.value, **payload})

        emit("run_started", {"goal": goal, "tools": tool_names})

        while True:
            step += 1
            violation = guard.check(step)
            if violation:
                transition(HarnessState.FAILED, reason=violation)
                emit("budget_exceeded", {"reason": violation})
                emit("run_finished", {"final_state": state.value})
                return HarnessResult(
                    final_state=state,
                    answer="",
                    steps=step - 1,
                    total_tokens=guard.total_tokens,
                    total_cost_usd=guard.total_cost_usd,
                    error=violation,
                    events=events,
                )

            transition(HarnessState.PLANNING)
            turn = self.llm_fn(list(messages), tool_names)
            guard.record_usage(turn.prompt_tokens, turn.completion_tokens, turn.cost_usd)
            emit(
                "llm_turn",
                {
                    "tool_calls": [c["name"] for c in turn.tool_calls],
                    "total_tokens": guard.total_tokens,
                    "total_cost_usd": guard.total_cost_usd,
                },
            )

            violation = guard.check(step)
            if violation:
                transition(HarnessState.FAILED, reason=violation)
                emit("budget_exceeded", {"reason": violation})
                emit("run_finished", {"final_state": state.value})
                return HarnessResult(
                    final_state=state,
                    answer="",
                    steps=step,
                    total_tokens=guard.total_tokens,
                    total_cost_usd=guard.total_cost_usd,
                    error=violation,
                    events=events,
                )

            if not turn.tool_calls:
                messages.append({"role": "assistant", "content": turn.content})
                transition(HarnessState.COMPLETED)
                emit("run_finished", {"final_state": state.value, "steps": step})
                return HarnessResult(
                    final_state=state,
                    answer=turn.content,
                    steps=step,
                    total_tokens=guard.total_tokens,
                    total_cost_usd=guard.total_cost_usd,
                    error=None,
                    events=events,
                )

            messages.append({"role": "assistant", "content": turn.content, "tool_calls": turn.tool_calls})
            transition(HarnessState.EXECUTING, count=len(turn.tool_calls))
            for idx, call in enumerate(turn.tool_calls):
                call_id = str(call.get("id") or f"call_{step}_{idx}")
                tool_name = str(call["name"])
                ok, output = self.registry.invoke(tool_name, call.get("args") or {})
                emit("tool_executed", {"tool": tool_name, "tool_call_id": call_id, "ok": ok})
                messages.append({"role": "tool", "tool_call_id": call_id, "name": tool_name, "content": output})
