"""Reference Solution: Matrix Multiplication, Numerically Stable Softmax & Cross-Entropy."""

from __future__ import annotations

import math


def matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    """Multiply matrix A (M x K) by matrix B (K x N) -> C (M x N)."""
    if not a or not b or not a[0] or not b[0]:
        raise ValueError("Input matrices must be non-empty.")
    m = len(a)
    k = len(a[0])
    if any(len(row) != k for row in a):
        raise ValueError("Matrix A has ragged rows.")
    k2 = len(b)
    n = len(b[0])
    if any(len(row) != n for row in b):
        raise ValueError("Matrix B has ragged rows.")
    if k != k2:
        raise ValueError(f"Incompatible shapes for matmul: ({m}, {k}) and ({k2}, {n}).")

    result: list[list[float]] = []
    for i in range(m):
        row_out: list[float] = []
        row_a = a[i]
        for j in range(n):
            acc = 0.0
            for t in range(k):
                acc += row_a[t] * b[t][j]
            row_out.append(acc)
        result.append(row_out)
    return result


def stable_softmax(logits: list[float]) -> list[float]:
    """Compute numerically stable softmax using max-shift."""
    if not logits:
        raise ValueError("logits must be non-empty.")
    m = max(logits)
    exps = [math.exp(z - m) for z in logits]
    denom = sum(exps)
    return [e / denom for e in exps]


def log_softmax(logits: list[float]) -> list[float]:
    """Compute log(softmax(logits)) via fused Log-Sum-Exp."""
    if not logits:
        raise ValueError("logits must be non-empty.")
    m = max(logits)
    log_denom = math.log(sum(math.exp(z - m) for z in logits))
    return [(z - m) - log_denom for z in logits]


def cross_entropy_loss(logits_batch: list[list[float]], targets: list[int]) -> float:
    """Compute mean cross-entropy loss across a batch."""
    if not logits_batch or len(logits_batch) != len(targets):
        raise ValueError("logits_batch and targets must be non-empty and have equal length.")
    total_loss = 0.0
    for logits, target in zip(logits_batch, targets):
        if not (0 <= target < len(logits)):
            raise ValueError(f"Target index {target} out of range for vocab size {len(logits)}.")
        lprobs = log_softmax(logits)
        total_loss += -lprobs[target]
    return total_loss / len(targets)


def perplexity(loss: float) -> float:
    """Return perplexity = exp(loss)."""
    return math.exp(loss)
