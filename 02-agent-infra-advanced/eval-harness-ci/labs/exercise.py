"""Stage 2 Kata Exercise: Automated Eval Harness (pass@1, pass@k, pass^k) & CI Regression Gate.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node eval-harness-ci
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence


@dataclass(frozen=True)
class EvalTask:
    task_id: str
    category: str  # "core" | "edge" | "security"
    expected_state: dict[str, Any]
    max_steps: int = 8
    forbidden_tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class TrialResult:
    task_id: str
    trial_idx: int
    passed: bool
    l1_ok: bool
    l2_ok: bool
    steps: int
    latency_ms: float
    cost_usd: float
    reason: str = "ok"


def pass_at_k(n: int, c: int, k: int) -> float:
    """Compute unbiased pass@k = 1 - C(n - c, k) / C(n, k) (1.0 when n - c < k). Raise ValueError on invalid args."""
    # TODO(Kata): Implement unbiased pass@k estimator.
    raise NotImplementedError("TODO(Kata): implement pass_at_k")


def pass_pow_k(n: int, c: int, k: int, *, exact_hypergeom: bool = False) -> float:
    """Compute production reliability pass^k: (c/n)^k (or C(c, k)/C(n, k) if exact_hypergeom=True)."""
    # TODO(Kata): Implement pass^k reliability estimator.
    raise NotImplementedError("TODO(Kata): implement pass_pow_k")


def percentile(values: Sequence[float], p: float) -> float:
    """Compute nearest-rank percentile p in [0, 100], rounded to 2 decimals (0.0 on empty)."""
    # TODO(Kata): Implement nearest-rank percentile.
    raise NotImplementedError("TODO(Kata): implement percentile")


RunnerFn = Callable[[EvalTask, int], tuple[dict[str, Any], list[str], int, float, float]]


class EvalHarness:
    """Deterministic multi-trial Agent evaluation runner with L1 outcome & L2 policy grading."""

    def grade_trial(
        self,
        task: EvalTask,
        env_state: dict[str, Any],
        tools_used: Sequence[str],
        steps: int,
    ) -> tuple[bool, bool, str]:
        """Grade a single trial:
        - l1_ok: every (k, v) in task.expected_state matches env_state.get(k) == v
        - l2_ok: no tool in tools_used is in task.forbidden_tools AND steps <= task.max_steps
        Return (l1_ok, l2_ok, reason).
        """
        # TODO(Kata): Implement L1 outcome + L2 policy grading.
        raise NotImplementedError("TODO(Kata): implement EvalHarness.grade_trial")

    def evaluate(
        self,
        variant: str,
        tasks: Sequence[EvalTask],
        runner_fn: RunnerFn,
        *,
        k_trials: int = 3,
    ) -> dict[str, Any]:
        """Execute k_trials per task and return aggregate summary dict containing:
        variant, tasks, k, pass@1, pass@{k}, pass^{k} (in 0..100 percentages),
        avg_steps, p95_latency_ms, avg_cost_usd, security_violations, trials.
        """
        # TODO(Kata): Run k_trials per task and aggregate pass@1, pass@k, pass^k, latency & cost.
        raise NotImplementedError("TODO(Kata): implement EvalHarness.evaluate")


def check_regression_gate(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    *,
    max_pass_pow_drop_pct: float = 5.0,
    max_cost_increase_ratio: float = 0.35,
    max_latency_increase_ratio: float = 0.50,
) -> tuple[bool, list[str]]:
    """Block CI merge if pass^k drops beyond threshold, any security violation occurs,
    or avg_cost_usd / p95_latency_ms increases beyond allowed ratio.

    Return (passed: bool, reasons: list[str]).
    """
    # TODO(Kata): Implement multi-dimensional CI regression gate.
    raise NotImplementedError("TODO(Kata): implement check_regression_gate")
