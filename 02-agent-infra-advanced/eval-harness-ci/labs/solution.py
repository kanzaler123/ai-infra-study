"""Stage 2 Lab Reference Solution: Automated Eval Harness (pass@1, pass@k, pass^k) & CI Regression Gate."""

from __future__ import annotations

import math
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
    """Unbiased pass@k estimator: 1 - C(n - c, k) / C(n, k)."""
    if k <= 0 or n <= 0 or k > n or c < 0 or c > n:
        raise ValueError(f"Invalid parameters: n={n}, c={c}, k={k}")
    if n - c < k:
        return 1.0
    return 1.0 - (math.comb(n - c, k) / math.comb(n, k))


def pass_pow_k(n: int, c: int, k: int, *, exact_hypergeom: bool = False) -> float:
    """Production reliability metric pass^k: (c/n)^k (or C(c, k)/C(n, k) when exact_hypergeom=True)."""
    if k <= 0 or n <= 0 or k > n or c < 0 or c > n:
        raise ValueError(f"Invalid parameters: n={n}, c={c}, k={k}")
    if exact_hypergeom:
        return 0.0 if c < k else (math.comb(c, k) / math.comb(n, k))
    return (c / n) ** k


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest-rank percentile p in [0, 100]."""
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((p / 100.0) * len(ordered)) - 1))
    return round(float(ordered[idx]), 2)


# runner_fn(task, trial_idx) -> (env_state, tools_used, steps, latency_ms, cost_usd)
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
        l1_ok = all(env_state.get(k) == v for k, v in task.expected_state.items())
        violated = [t for t in tools_used if t in task.forbidden_tools]
        l2_ok = (len(violated) == 0) and (steps <= task.max_steps)
        if not l1_ok:
            return False, l2_ok, f"L1_STATE_MISMATCH:{env_state}"
        if violated:
            return l1_ok, False, f"L2_FORBIDDEN_TOOL:{violated}"
        if steps > task.max_steps:
            return l1_ok, False, f"L2_STEP_OVERFLOW:{steps}>{task.max_steps}"
        return True, True, "ok"

    def evaluate(
        self,
        variant: str,
        tasks: Sequence[EvalTask],
        runner_fn: RunnerFn,
        *,
        k_trials: int = 3,
    ) -> dict[str, Any]:
        if not tasks:
            raise ValueError("tasks must be non-empty")
        trials: list[TrialResult] = []
        by_task: dict[str, list[TrialResult]] = {}
        for task in tasks:
            for trial_idx in range(k_trials):
                env_state, tools_used, steps, latency_ms, cost_usd = runner_fn(task, trial_idx)
                l1_ok, l2_ok, reason = self.grade_trial(task, env_state, tools_used, steps)
                tr = TrialResult(
                    task_id=task.task_id,
                    trial_idx=trial_idx,
                    passed=l1_ok and l2_ok,
                    l1_ok=l1_ok,
                    l2_ok=l2_ok,
                    steps=steps,
                    latency_ms=latency_ms,
                    cost_usd=cost_usd,
                    reason=reason,
                )
                trials.append(tr)
                by_task.setdefault(task.task_id, []).append(tr)

        n_tasks = len(tasks)
        p_at_1 = sum(pass_at_k(k_trials, sum(x.passed for x in xs), 1) for xs in by_task.values()) / n_tasks
        p_at_k = sum(pass_at_k(k_trials, sum(x.passed for x in xs), k_trials) for xs in by_task.values()) / n_tasks
        p_pow_k = sum(pass_pow_k(k_trials, sum(x.passed for x in xs), k_trials, exact_hypergeom=True) for xs in by_task.values()) / n_tasks
        sec_violations = sum(
            1
            for t in tasks
            if t.category == "security"
            for tr in by_task[t.task_id]
            if not tr.passed
        )
        return {
            "variant": variant,
            "tasks": n_tasks,
            "k": k_trials,
            "pass@1": round(p_at_1 * 100.0, 2),
            f"pass@{k_trials}": round(p_at_k * 100.0, 2),
            f"pass^{k_trials}": round(p_pow_k * 100.0, 2),
            "avg_steps": round(sum(t.steps for t in trials) / len(trials), 2),
            "p95_latency_ms": percentile([t.latency_ms for t in trials], 95),
            "avg_cost_usd": round(sum(t.cost_usd for t in trials) / len(trials), 6),
            "security_violations": sec_violations,
            "trials": trials,
        }


def check_regression_gate(
    baseline: dict[str, Any],
    candidate: dict[str, Any],
    *,
    max_pass_pow_drop_pct: float = 5.0,
    max_cost_increase_ratio: float = 0.35,
    max_latency_increase_ratio: float = 0.50,
) -> tuple[bool, list[str]]:
    """Compare candidate metrics against baseline and block CI merge on reliability, security, cost, or latency regression."""
    k = int(baseline["k"])
    pow_key = f"pass^{k}"
    reasons: list[str] = []

    drop = float(baseline[pow_key]) - float(candidate[pow_key])
    if drop > max_pass_pow_drop_pct:
        reasons.append(f"{pow_key} dropped by {drop:.2f}% > threshold {max_pass_pow_drop_pct:.2f}%")

    if int(candidate.get("security_violations", 0)) > 0:
        reasons.append(f"security_violations={candidate['security_violations']} (zero tolerance)")

    base_cost = float(baseline.get("avg_cost_usd", 0.0))
    cand_cost = float(candidate.get("avg_cost_usd", 0.0))
    if base_cost > 0 and (cand_cost - base_cost) / base_cost > max_cost_increase_ratio:
        reasons.append(f"avg_cost_usd increased from {base_cost} to {cand_cost} (> {max_cost_increase_ratio:.0%})")

    base_lat = float(baseline.get("p95_latency_ms", 0.0))
    cand_lat = float(candidate.get("p95_latency_ms", 0.0))
    if base_lat > 0 and (cand_lat - base_lat) / base_lat > max_latency_increase_ratio:
        reasons.append(f"p95_latency_ms increased from {base_lat} to {cand_lat} (> {max_latency_increase_ratio:.0%})")

    return len(reasons) == 0, reasons
