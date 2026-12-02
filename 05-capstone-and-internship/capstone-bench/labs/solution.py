"""Stage 5 Lab (Solution): Controlled A/B Ablation & Percentile Statistics Engine."""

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
    verdict: str


def percentile(values: Sequence[float], p: float) -> float:
    if not values:
        raise ValueError("values must be non-empty")
    if p < 0.0 or p > 1.0:
        raise ValueError("p must be in [0.0, 1.0]")
    s = sorted(values)
    pos = p * (len(s) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(s[lo])
    return float(s[lo] + (pos - lo) * (s[hi] - s[lo]))


def bootstrap_median_ci(
    values: Sequence[float],
    n_boot: int = 500,
    alpha: float = 0.05,
    seed: int = 42,
) -> tuple[float, float]:
    if not values:
        raise ValueError("values must be non-empty")
    if n_boot < 10 or not (0.0 < alpha < 1.0):
        raise ValueError("Invalid bootstrap parameters")
    rng = random.Random(seed)
    n = len(values)
    medians = [float(statistics.median(rng.choices(values, k=n))) for _ in range(n_boot)]
    return percentile(medians, alpha / 2.0), percentile(medians, 1.0 - alpha / 2.0)


def summarize_variant(
    name: str,
    samples: Sequence[BenchSample],
    warmup_ratio: float = 0.1,
    n_boot: int = 500,
    seed: int = 42,
) -> VariantSummary:
    if not (0.0 <= warmup_ratio < 1.0):
        raise ValueError("warmup_ratio must be in [0.0, 1.0)")
    drop_n = int(len(samples) * warmup_ratio)
    trimmed = samples[drop_n:]
    if not trimmed:
        raise ValueError("No valid samples left after warmup trimming")

    lats = [s.latency_ms for s in trimmed]
    ttfts = [s.ttft_ms for s in trimmed]
    return VariantSummary(
        name=name,
        valid_n=len(trimmed),
        p50_ms=percentile(lats, 0.50),
        p95_ms=percentile(lats, 0.95),
        p99_ms=percentile(lats, 0.99),
        ttft_p95_ms=percentile(ttfts, 0.95),
        ci95_p50=bootstrap_median_ci(lats, n_boot=n_boot, alpha=0.05, seed=seed),
        peak_mem_mb=max(s.peak_mem_mb for s in trimmed),
        pass_rate=sum(1 for s in trimmed if s.passed) / len(trimmed),
    )


def compare_ablation(
    baseline: VariantSummary,
    candidate: VariantSummary,
    max_pass_drop: float = 0.01,
) -> RegressionReport:
    if candidate.p50_ms <= 0 or candidate.p95_ms <= 0:
        raise ValueError("Latencies must be strictly positive")
    speedup_p50 = baseline.p50_ms / candidate.p50_ms
    speedup_p95 = baseline.p95_ms / candidate.p95_ms
    mem_delta_mb = candidate.peak_mem_mb - baseline.peak_mem_mb
    pass_rate_delta = candidate.pass_rate - baseline.pass_rate
    significant = candidate.ci95_p50[1] < baseline.ci95_p50[0]
    regressed = pass_rate_delta < -max_pass_drop
    if regressed:
        verdict = "BLOCK_QUALITY_REGRESSION"
    elif significant:
        verdict = "SHIP_IMPROVED"
    else:
        verdict = "NO_SIGNIFICANT_GAIN"
    return RegressionReport(
        baseline=baseline.name,
        candidate=candidate.name,
        speedup_p50=speedup_p50,
        speedup_p95=speedup_p95,
        mem_delta_mb=mem_delta_mb,
        pass_rate_delta=pass_rate_delta,
        significant_improvement=significant,
        quality_regressed=regressed,
        verdict=verdict,
    )


def render_ablation_markdown(
    baseline: VariantSummary,
    candidates: Sequence[VariantSummary],
    max_pass_drop: float = 0.01,
) -> str:
    lines = [
        "| Variant | N | P50 (95% CI) | P95 | P99 | Speedup | Mem Delta (MB) | Pass Rate | Verdict |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        (
            f"| `{baseline.name}` | {baseline.valid_n} | "
            f"{baseline.p50_ms:.1f} [{baseline.ci95_p50[0]:.1f}, {baseline.ci95_p50[1]:.1f}] | "
            f"{baseline.p95_ms:.1f} | {baseline.p99_ms:.1f} | 1.00x | +0.0 | "
            f"{baseline.pass_rate * 100:.1f}% | `BASELINE` |"
        ),
    ]
    for cand in candidates:
        rep = compare_ablation(baseline, cand, max_pass_drop=max_pass_drop)
        sign = "+" if rep.mem_delta_mb >= 0 else ""
        lines.append(
            f"| `{cand.name}` | {cand.valid_n} | "
            f"{cand.p50_ms:.1f} [{cand.ci95_p50[0]:.1f}, {cand.ci95_p50[1]:.1f}] | "
            f"{cand.p95_ms:.1f} | {cand.p99_ms:.1f} | **{rep.speedup_p50:.2f}x** | "
            f"{sign}{rep.mem_delta_mb:.1f} | {cand.pass_rate * 100:.1f}% | `{rep.verdict}` |"
        )
    return "\n".join(lines)
