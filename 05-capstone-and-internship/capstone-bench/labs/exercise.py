"""Stage 5 Lab (Exercise): Controlled A/B Ablation & Percentile Statistics Engine.

Complete all TODO functions below so `test_correctness.py` passes!
Run:
    python scripts/run-labs.py --node capstone-bench
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Sequence


@dataclass(frozen=True)
class BenchSample:
    """One recorded benchmark request sample."""

    latency_ms: float
    ttft_ms: float
    peak_mem_mb: float
    passed: bool


@dataclass(frozen=True)
class VariantSummary:
    """Aggregated percentile, CI, memory, and pass-rate summary for one ablation variant."""

    name: str
    valid_n: int
    p50_ms: float
    p95_ms: float
    p99_ms: float
    ttft_p95_ms: float
    ci95_p50: tuple[float, float]
    peak_mem_mb: float
    pass_rate: float


@dataclass(frozen=True)
class RegressionReport:
    """Statistical comparison and ship/block verdict between Baseline and Candidate."""

    baseline: str
    candidate: str
    speedup_p50: float
    speedup_p95: float
    mem_delta_mb: float
    pass_rate_delta: float
    significant_improvement: bool
    quality_regressed: bool
    verdict: str  # "SHIP_IMPROVED" | "BLOCK_QUALITY_REGRESSION" | "NO_SIGNIFICANT_GAIN"


def percentile(values: Sequence[float], p: float) -> float:
    """Exact linear-interpolation percentile on `values` for `p in [0.0, 1.0]`.

    Requirements:
    - Raise `ValueError` if `values` is empty or `p < 0.0` or `p > 1.0`.
    - Sort a copy of `values`: `s = sorted(values)`.
    - Compute fractional position `pos = p * (len(s) - 1)`, `lo = floor(pos)`, `hi = ceil(pos)`,
      and linearly interpolate `s[lo] + (pos - lo) * (s[hi] - s[lo])`.
    """
    raise NotImplementedError("TODO: implement linear-interpolation percentile")


def bootstrap_median_ci(
    values: Sequence[float],
    n_boot: int = 500,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float]:
    """Compute deterministic seeded bootstrap confidence interval `(lo, hi)` for the median.

    Requirements:
    - Validate `values` non-empty, `n_boot >= 10`, and `0.0 < alpha < 1.0`.
    - Use `rng = random.Random(seed)` and draw `n_boot` bootstrap resamples of length `len(values)`
      via `rng.choices(values, k=len(values))`, computing `statistics.median(sample)` each time.
    - Return `(percentile(boot_medians, alpha / 2.0), percentile(boot_medians, 1.0 - alpha / 2.0))`.
    """
    raise NotImplementedError("TODO: implement deterministic bootstrap_median_ci")


def summarize_variant(
    name: str,
    samples: Sequence[BenchSample],
    warmup_ratio: float = 0.1,
    n_boot: int = 500,
    seed: int = 42,
) -> VariantSummary:
    """Trim leading warmup samples and compute P50/P95/P99, CI, peak memory, and pass rate.

    Requirements:
    - Validate `0.0 <= warmup_ratio < 1.0` and at least 1 sample remains after dropping
      `drop_n = int(len(samples) * warmup_ratio)` leading samples.
    - Compute:
      - `p50_ms`, `p95_ms`, `p99_ms` from trimmed `latency_ms`
      - `ttft_p95_ms` from trimmed `ttft_ms`
      - `ci95_p50` via `bootstrap_median_ci(latencies, n_boot=n_boot, alpha=0.05, seed=seed)`
      - `peak_mem_mb = max(s.peak_mem_mb for s in trimmed)`
      - `pass_rate = sum(1 for s in trimmed if s.passed) / len(trimmed)`
    """
    raise NotImplementedError("TODO: implement warmup-trimmed summarize_variant")


def compare_ablation(
    baseline: VariantSummary,
    candidate: VariantSummary,
    max_pass_drop: float = 0.01,
) -> RegressionReport:
    """Compare candidate against baseline with statistical significance & quality regression gate.

    Rules:
    - `speedup_p50 = baseline.p50_ms / candidate.p50_ms`
    - `speedup_p95 = baseline.p95_ms / candidate.p95_ms`
    - `mem_delta_mb = candidate.peak_mem_mb - baseline.peak_mem_mb`
    - `pass_rate_delta = candidate.pass_rate - baseline.pass_rate`
    - `significant_improvement = candidate.ci95_p50[1] < baseline.ci95_p50[0]`
      (non-overlapping 95% CIs strictly favoring candidate!)
    - `quality_regressed = pass_rate_delta < -max_pass_drop`
    - `verdict`:
      - `"BLOCK_QUALITY_REGRESSION"` if `quality_regressed`
      - `"SHIP_IMPROVED"` if `significant_improvement`
      - `"NO_SIGNIFICANT_GAIN"` otherwise
    """
    raise NotImplementedError("TODO: implement compare_ablation with regression gating")


def render_ablation_markdown(
    baseline: VariantSummary,
    candidates: Sequence[VariantSummary],
    max_pass_drop: float = 0.01,
) -> str:
    """Render a GitHub-Flavored Markdown ablation table comparing baseline + all candidates.

    Table columns MUST include:
    `| Variant | N | P50 (95% CI) | P95 | P99 | Speedup | Mem Delta (MB) | Pass Rate | Verdict |`
    - Row 1 is `baseline` with speedup `1.00x`, mem delta `+0.0`, verdict `BASELINE`.
    - Subsequent rows evaluate each candidate via `compare_ablation(baseline, cand, max_pass_drop)`.
    """
    raise NotImplementedError("TODO: implement render_ablation_markdown")
