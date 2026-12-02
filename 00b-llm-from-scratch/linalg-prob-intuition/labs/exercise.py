"""Kata Exercise: Matrix Multiplication, Numerically Stable Softmax & Cross-Entropy.

Implement the TODO functions using only Python standard library (`math`).
Run verification from workspace root:
    python scripts/run-labs.py --node linalg-prob-intuition
"""

from __future__ import annotations

import math


def matmul(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    """Multiply matrix A (M x K) by matrix B (K x N) -> C (M x N).

    Raise ValueError if either matrix is empty, ragged, or inner dimensions do not match.
    """
    # TODO(Kata): Validate matrix dimensions and compute C[i][j] = sum_k A[i][k] * B[k][j]
    raise NotImplementedError("Implement matmul(a, b) in exercise.py")


def stable_softmax(logits: list[float]) -> list[float]:
    """Compute numerically stable softmax using max-shift: exp(z_i - m) / sum_j exp(z_j - m).

    Raise ValueError if logits is empty.
    """
    # TODO(Kata): Subtract max(logits) before calling math.exp to prevent overflow
    raise NotImplementedError("Implement stable_softmax(logits) in exercise.py")


def log_softmax(logits: list[float]) -> list[float]:
    """Compute log(softmax(logits)) via fused Log-Sum-Exp without underflow.

    Formula: (z_i - m) - log(sum_j exp(z_j - m)), where m = max(logits).
    Raise ValueError if logits is empty.
    """
    # TODO(Kata): Implement fused log-sum-exp log_softmax
    raise NotImplementedError("Implement log_softmax(logits) in exercise.py")


def cross_entropy_loss(logits_batch: list[list[float]], targets: list[int]) -> float:
    """Compute mean cross-entropy loss over a batch of logit vectors and target class indices.

    Raise ValueError if batch is empty, lengths differ, or any target index is out of range.
    """
    # TODO(Kata): Use log_softmax to compute average -log_probs[target]
    raise NotImplementedError("Implement cross_entropy_loss(logits_batch, targets) in exercise.py")


def perplexity(loss: float) -> float:
    """Convert mean cross-entropy loss (in nats) to perplexity: exp(loss)."""
    # TODO(Kata): Return math.exp(loss)
    raise NotImplementedError("Implement perplexity(loss) in exercise.py")
