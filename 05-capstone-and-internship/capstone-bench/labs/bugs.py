"""Stage 5 Fault-Injection Drills (`capstone-bench`).

Demonstrates 3 classic benchmark distortion traps against `solution.py`:
  1. Forgetting warmup trimming lets cold-start compilation spikes inflate P99 by 30x.
  2. Reporting arithmetic Mean hides catastrophic P99 tail latency blowups.
  3. Shipping a 2.5x speedup without quality gating passes silent 15% accuracy regression.
"""

from __future__ import annotations

from solution import BenchSample, compare_ablation, percentile, summarize_variant


def drill_1_untrimmed_warmup_distortion() -> None:
    samples = [BenchSample(3500.0, 3000.0, 12000.0, True) for _ in range(4)] + [
        BenchSample(100.0 + (i % 4), 25.0, 8000.0, True) for i in range(46)
    ]
    untrimmed = summarize_variant("no_trim", samples, warmup_ratio=0.0)
    trimmed = summarize_variant("trimmed_10pct", samples, warmup_ratio=0.1)
    assert untrimmed.p99_ms > trimmed.p99_ms * 25.0
    print(
        f"[BUG 1 REPRODUCED] Untrimmed warmup inflated P99 from {trimmed.p99_ms:.1f}ms -> {untrimmed.p99_ms:.1f}ms"
    )


def drill_2_mean_hides_tail_blowup() -> None:
    lats = [25.0] * 97 + [1200.0, 1800.0, 2400.0]
    mean_ms = sum(lats) / len(lats)
    p99_ms = percentile(lats, 0.99)
    assert mean_ms < 90.0 and p99_ms > 1800.0
    print(
        f"[BUG 2 REPRODUCED] Mean latency looks calm ({mean_ms:.1f}ms) while P99 exploded to {p99_ms:.1f}ms ({p99_ms/mean_ms:.1f}x!)"
    )


def drill_3_silent_quality_regression_blocked() -> None:
    base = summarize_variant("B0", [BenchSample(400.0, 100.0, 9000.0, True) for _ in range(40)])
    bad_fast = summarize_variant(
        "aggressive_int3",
        [BenchSample(160.0, 35.0, 5000.0, i % 6 != 0) for i in range(40)],
    )
    rep = compare_ablation(base, bad_fast)
    assert rep.speedup_p50 > 2.0 and rep.verdict == "BLOCK_QUALITY_REGRESSION"
    print(
        f"[BUG 3 REPRODUCED] Candidate achieved {rep.speedup_p50:.2f}x speedup but dropped pass rate by "
        f"{rep.pass_rate_delta*100:.1f}% -> gate verdict: {rep.verdict}"
    )


if __name__ == "__main__":
    drill_1_untrimmed_warmup_distortion()
    drill_2_mean_hides_tail_blowup()
    drill_3_silent_quality_regression_blocked()
    print("All 3 Capstone Benchmark fault-injection drills verified.")
