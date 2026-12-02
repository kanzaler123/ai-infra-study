"""Stage 2 Kata Exercise: Tool Recorder, Deterministic Offline Mock Replay, Drift Detection & Failure Taxonomy.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node trajectory-replay
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Sequence

VOLATILE_KEYS = frozenset({"request_id", "timestamp", "trace_id"})


def canonical_args_hash(args: dict[str, Any]) -> str:
    """Strip VOLATILE_KEYS, serialize with sort_keys=True compact JSON, and return 16-hex-char SHA-256."""
    # TODO(Kata): Implement canonical argument hashing ignoring volatile metadata fields.
    raise NotImplementedError("TODO(Kata): implement canonical_args_hash")


@dataclass
class ToolInteraction:
    step_idx: int
    tool_name: str
    args: dict[str, Any]
    args_hash: str
    result: Any
    ok: bool = True


@dataclass
class TrajectoryCassette:
    run_id: str
    steps: list[ToolInteraction] = field(default_factory=list)
    failure_tag: str | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, raw: str) -> "TrajectoryCassette":
        data = json.loads(raw)
        steps = [ToolInteraction(**item) for item in data.get("steps", [])]
        return cls(run_id=data["run_id"], steps=steps, failure_tag=data.get("failure_tag"))


class CassetteDriftError(KeyError):
    """Raised when offline replay diverges from recorded trajectory steps, tool name, or canonical arguments."""

    def __init__(self, drift_kind: str, message: str) -> None:
        self.drift_kind = drift_kind  # "STEP_MISSING" | "TOOL_DRIFT" | "ARGS_DRIFT"
        super().__init__(f"[{drift_kind}] {message}")


class TrajectoryRecorder:
    """Intercepts live tool calls and records canonical interactions into a TrajectoryCassette."""

    def __init__(
        self,
        run_id: str,
        live_tools: dict[str, Callable[[dict[str, Any]], Any]],
    ) -> None:
        self.live_tools = live_tools
        self.cassette = TrajectoryCassette(run_id=run_id)

    def call(self, step_idx: int, tool_name: str, args: dict[str, Any]) -> ToolInteraction:
        """Execute live_tools[tool_name] with volatile keys stripped, capture result or exception
        into a ToolInteraction (ok=True/False), append to self.cassette.steps, and return it.
        """
        # TODO(Kata): Implement live tool call recording into TrajectoryCassette.
        raise NotImplementedError("TODO(Kata): implement TrajectoryRecorder.call")


class MockReplayEngine:
    """Offline zero-side-effect replay engine with strict step, tool-name, and argument-drift detection."""

    def __init__(self, cassette: TrajectoryCassette) -> None:
        self.cassette = cassette
        self._by_step: dict[int, ToolInteraction] = {st.step_idx: st for st in cassette.steps}
        self.replayed_count = 0

    def replay_call(self, step_idx: int, tool_name: str, args: dict[str, Any]) -> ToolInteraction:
        """Deterministically return the recorded ToolInteraction without calling any real tool.

        Raise CassetteDriftError with:
        - 'STEP_MISSING' if step_idx was not recorded
        - 'TOOL_DRIFT' if recorded.tool_name != tool_name
        - 'ARGS_DRIFT' if canonical_args_hash(args) != recorded.args_hash
        Increment self.replayed_count on exact hit.
        """
        # TODO(Kata): Implement strict offline mock replay and drift classification.
        raise NotImplementedError("TODO(Kata): implement MockReplayEngine.replay_call")


def summarize_failure_taxonomy(cassettes: Sequence[TrajectoryCassette]) -> list[tuple[str, int]]:
    """Count non-None failure_tag values across cassettes, sorted by (-count, tag)."""
    # TODO(Kata): Implement Failure Taxonomy Pareto frequency summary.
    raise NotImplementedError("TODO(Kata): implement summarize_failure_taxonomy")
