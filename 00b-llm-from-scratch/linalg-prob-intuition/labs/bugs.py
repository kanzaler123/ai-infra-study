"""Fault-Injection Drill for linalg-prob-intuition.

Demonstrates two real production numerical bugs and their clean fixes:
  1. Naive softmax overflow on large logits (exp(1000) -> OverflowError).
  2. Naive -log(softmax(z)[target]) underflow to log(0) on low-probability targets.
"""

from __future__ import annotations

import math
from solution import log_softmax, stable_softmax


def naive_softmax_buggy(logits: list[float]) -> list[float]:
    exps = [math.exp(z) for z in logits]
    s = sum(exps)
    return [e / s for e in exps]


def naive_ce_from_softmax_buggy(logits: list[float], target: int) -> float:
    probs = stable_softmax(logits)
    return -math.log(probs[target])


def main() -> int:
    print("=== Bug 1: Naive Softmax Overflow (missing max-shift) ===")
    large_logits = [1000.0, 1001.0, 999.0]
    try:
        _ = naive_softmax_buggy(large_logits)
    except OverflowError as exc:
        print(f"  [BUGGY] naive_softmax({large_logits}) -> OverflowError: {exc}")
    fixed_probs = stable_softmax(large_logits)
    print(f"  [FIXED] stable_softmax({large_logits}) -> {[round(p, 4) for p in fixed_probs]}")

    print("\n=== Bug 2: Naive -log(softmax(z)[y]) Underflow to log(0) ===")
    extreme_logits = [-800.0, 0.0]
    target_idx = 0
    try:
        _ = naive_ce_from_softmax_buggy(extreme_logits, target_idx)
    except ValueError as exc:
        print(f"  [BUGGY] -log(softmax({extreme_logits})[0]) -> ValueError: {exc} (prob underflowed to 0.0)")
    fixed_loss = -log_softmax(extreme_logits)[target_idx]
    print(f"  [FIXED] -log_softmax({extreme_logits})[0] -> {fixed_loss:.4f} (exact, finite!)")

    print("\n[DRILL OK] Observed both overflow and underflow failure modes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
