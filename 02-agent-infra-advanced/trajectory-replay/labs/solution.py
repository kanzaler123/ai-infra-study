"""Stage 2 Lab Reference Solution: Tool Recorder, Deterministic Offline Mock Replay, Drift Detection & Failure Taxonomy."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Sequence

VOLATILE_KEYS = frozenset({"request_id", "timestamp", "trace_id"})


def canonical_args_hash(args: dict[str, Any]) -> str:
    """Strip volatile metadata keys and hash canonical sorted JSON to a 16-hex-char digest."""
    cleaned = {k: v for k, v in args.items() if k not in VOLATILE_KEYS}
    blob = json.dumps(cleaned, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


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
        if tool_name not in self.live_tools:
            raise KeyError(f"Unknown live tool: {tool_name}")
        ahash = canonical_args_hash(args)
        cleaned_args = {k: v for k, v in args.items() if k not in VOLATILE_KEYS}
        try:
            res = self.live_tools[tool_name](cleaned_args)
            interaction = ToolInteraction(
                step_idx=step_idx,
                tool_name=tool_name,
                args=cleaned_args,
                args_hash=ahash,
                result=res,
                ok=True,
            )
        except Exception as exc:
            interaction = ToolInteraction(
                step_idx=step_idx,
                tool_name=tool_name,
                args=cleaned_args,
                args_hash=ahash,
                result=f"{type(exc).__name__}: {exc}",
                ok=False,
            )
        self.cassette.steps.append(interaction)
        return interaction


class MockReplayEngine:
    """Offline zero-side-effect replay engine with strict step, tool-name, and argument-drift detection."""

    def __init__(self, cassette: TrajectoryCassette) -> None:
        self.cassette = cassette
        self._by_step: dict[int, ToolInteraction] = {st.step_idx: st for st in cassette.steps}
        self.replayed_count = 0

    def replay_call(self, step_idx: int, tool_name: str, args: dict[str, Any]) -> ToolInteraction:
        recorded = self._by_step.get(step_idx)
        if recorded is None:
            raise CassetteDriftError("STEP_MISSING", f"No recorded interaction at step {step_idx}")
        if recorded.tool_name != tool_name:
            raise CassetteDriftError(
                "TOOL_DRIFT",
                f"Step {step_idx} expected tool '{recorded.tool_name}', got '{tool_name}'",
            )
        actual_hash = canonical_args_hash(args)
        if actual_hash != recorded.args_hash:
            raise CassetteDriftError(
                "ARGS_DRIFT",
                f"Step {step_idx} args drift for '{tool_name}': expected {recorded.args_hash}, got {actual_hash}",
            )
        self.replayed_count += 1
        return recorded


def summarize_failure_taxonomy(cassettes: Sequence[TrajectoryCassette]) -> list[tuple[str, int]]:
    """Aggregate non-None failure_tag values into a descending Pareto list [(tag, count), ...]."""
    counts = Counter(c.failure_tag for c in cassettes if c.failure_tag)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))
