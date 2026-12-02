"""Stage 1 Kata Exercise: Explicit FSM Agent Loop with Spin-Loop Breaker & Event Stream.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node agent-loop-fsm
"""

from __future__ import annotations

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
    """Return a deterministic signature for a batch of tool calls regardless of JSON key order.

    Example:
        [{"name": "add", "args": {"b": 2, "a": 1}}] -> 'add:{"a":1,"b":2}'
        Multiple calls are joined by '|'.
    """
    # TODO(Kata): Serialize each call's name and sort_keys canonical JSON args, joined by "|".
    raise NotImplementedError("TODO(Kata): implement canonical_tool_signature")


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
        """Execute the explicit FSM loop: INIT -> THINKING -> ACTING -> OBSERVING -> COMPLETED/FAILED.

        Requirements:
        1. Emit structured events ("state", {...}) and ("breaker", {...}) to trace.events and on_event.
        2. Terminate with COMPLETED when turn.stop_reason == "end_turn".
        3. Detect consecutive repeated canonical_tool_signature calls >= spin_limit -> FAILED with "Spin loop" in error.
        4. Catch unknown tools and tool runtime exceptions as "[ERROR] ..." observations fed back to messages.
        5. Enforce max_steps hard cap -> FAILED with ("breaker", {"reason": "max_steps"}).
        """
        # TODO(Kata): Implement the explicit FSM loop with guardrails and event emission.
        raise NotImplementedError("TODO(Kata): implement ExplicitFSMAgent.run")
