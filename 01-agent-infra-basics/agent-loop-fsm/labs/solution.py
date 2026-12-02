"""Stage 1 Lab Reference Solution: Explicit FSM Agent Loop with Spin-Loop Breaker & Event Stream."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


class AgentState(str, Enum):
    INIT = "INIT"
    THINKING = "THINKING"
    ACTING = "ACTING"
    OBSERVING = "OBSERVING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class AgentTurn:
    stop_reason: str  # "end_turn" | "tool_calls"
    content: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class RunTrace:
    final_state: AgentState
    answer: str
    steps: int
    error: str | None = None
    events: list[tuple[str, dict[str, Any]]] = field(default_factory=list)


def canonical_tool_signature(tool_calls: list[dict[str, Any]]) -> str:
    """Return a deterministic signature for a batch of tool calls regardless of JSON key order."""
    parts = []
    for call in tool_calls:
        name = str(call["name"])
        args_blob = json.dumps(call.get("args") or {}, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        parts.append(f"{name}:{args_blob}")
    return "|".join(parts)


class ExplicitFSMAgent:
    """Explicit finite-state-machine Agent loop with spin-loop and max-step guardrails."""

    def __init__(
        self,
        llm_fn: Callable[[list[dict[str, Any]]], AgentTurn],
        tools: dict[str, Callable[[dict[str, Any]], str]],
        *,
        max_steps: int = 8,
        spin_limit: int = 3,
        on_event: Callable[[str, dict[str, Any]], None] | None = None,
    ) -> None:
        self.llm_fn = llm_fn
        self.tools = tools
        self.max_steps = max_steps
        self.spin_limit = spin_limit
        self.on_event = on_event

    def run(self, user_prompt: str) -> RunTrace:
        state = AgentState.INIT
        messages: list[dict[str, Any]] = [{"role": "user", "content": user_prompt}]
        events: list[tuple[str, dict[str, Any]]] = []
        recent_sigs: list[str] = []
        steps = 0

        def emit(ev: str, payload: dict[str, Any]) -> None:
            events.append((ev, payload))
            if self.on_event is not None:
                self.on_event(ev, payload)

        emit("state", {"to": state.value})

        while steps < self.max_steps:
            state = AgentState.THINKING
            steps += 1
            emit("state", {"to": state.value, "step": steps})
            turn = self.llm_fn(messages)

            if turn.stop_reason == "end_turn":
                state = AgentState.COMPLETED
                emit("state", {"to": state.value, "step": steps})
                return RunTrace(final_state=state, answer=turn.content, steps=steps, events=events)

            state = AgentState.ACTING
            emit("state", {"to": state.value, "calls": len(turn.tool_calls)})
            sig = canonical_tool_signature(turn.tool_calls)
            recent_sigs.append(sig)
            if len(recent_sigs) >= self.spin_limit and len(set(recent_sigs[-self.spin_limit :])) == 1:
                state = AgentState.FAILED
                emit("breaker", {"reason": "spin_loop", "signature": sig})
                return RunTrace(
                    final_state=state,
                    answer="",
                    steps=steps,
                    error=f"Spin loop detected on {sig}",
                    events=events,
                )

            obs_parts: list[str] = []
            for call in turn.tool_calls:
                name = call["name"]
                fn = self.tools.get(name)
                if fn is None:
                    obs_parts.append(f"[ERROR] unknown tool: {name}")
                else:
                    try:
                        obs_parts.append(str(fn(call.get("args") or {})))
                    except Exception as exc:
                        obs_parts.append(f"[ERROR] {type(exc).__name__}: {exc}")

            state = AgentState.OBSERVING
            messages.append({"role": "tool", "content": "\n".join(obs_parts)})
            emit("state", {"to": state.value, "step": steps})

        state = AgentState.FAILED
        emit("breaker", {"reason": "max_steps"})
        return RunTrace(final_state=state, answer="", steps=steps, error="Max steps exceeded", events=events)
