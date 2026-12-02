"""Kata Exercise: Scalar Autograd Engine (micrograd from scratch).

Implement the Value autograd engine, finite-difference checker, and one SGD step
using only Python standard library (`math`).
Run verification from workspace root:
    python scripts/run-labs.py --node micrograd-autograd
"""

from __future__ import annotations

import math
from typing import Callable


class Value:
    """Stores a single scalar value and its gradient inside a dynamic DAG."""

    def __init__(self, data: float, _children: tuple["Value", ...] = (), _op: str = "") -> None:
        self.data = float(data)
        self.grad = 0.0
        self._backward: Callable[[], None] = lambda: None
        self._prev: set[Value] = set(_children)
        self._op = _op

    def __repr__(self) -> str:
        return f"Value(data={self.data:.6f}, grad={self.grad:.6f})"

    def __add__(self, other: "Value | float | int") -> "Value":
        # TODO(Kata): Implement forward addition and += backward closure
        raise NotImplementedError("Implement Value.__add__ in exercise.py")

    def __radd__(self, other: "Value | float | int") -> "Value":
        return self + other

    def __mul__(self, other: "Value | float | int") -> "Value":
        # TODO(Kata): Implement forward multiplication and += backward closure
        raise NotImplementedError("Implement Value.__mul__ in exercise.py")

    def __rmul__(self, other: "Value | float | int") -> "Value":
        return self * other

    def __pow__(self, other: int | float) -> "Value":
        # TODO(Kata): Support int/float power with derivative other * self.data**(other - 1)
        raise NotImplementedError("Implement Value.__pow__ in exercise.py")

    def __neg__(self) -> "Value":
        return self * -1.0

    def __sub__(self, other: "Value | float | int") -> "Value":
        return self + (-other)

    def __rsub__(self, other: "Value | float | int") -> "Value":
        return Value(other) + (-self)

    def __truediv__(self, other: "Value | float | int") -> "Value":
        return self * (other ** -1)

    def __rtruediv__(self, other: "Value | float | int") -> "Value":
        return Value(other) * (self ** -1)

    def relu(self) -> "Value":
        # TODO(Kata): Implement ReLU forward and backward
        raise NotImplementedError("Implement Value.relu in exercise.py")

    def tanh(self) -> "Value":
        # TODO(Kata): Implement tanh forward and backward (1 - t**2)
        raise NotImplementedError("Implement Value.tanh in exercise.py")

    def exp(self) -> "Value":
        # TODO(Kata): Implement exp forward and backward
        raise NotImplementedError("Implement Value.exp in exercise.py")

    def backward(self) -> None:
        """Run reverse-mode autodiff via post-order DFS topological sort."""
        # TODO(Kata): Build topological order, set self.grad = 1.0, traverse reversed(topo)
        raise NotImplementedError("Implement Value.backward in exercise.py")


def numerical_grad(fn: Callable[[list[float]], float], xs: list[float], eps: float = 1e-5) -> list[float]:
    """Estimate partial derivatives of scalar function `fn(xs)` via central finite differences."""
    # TODO(Kata): Return [(fn(x+eps*e_i) - fn(x-eps*e_i)) / (2*eps) for each i]
    raise NotImplementedError("Implement numerical_grad in exercise.py")


def train_tiny_mlp_step(
    weights: list[Value],
    bias: Value,
    x: list[float],
    target: float,
    lr: float,
) -> float:
    """Perform one SGD step on y_hat = tanh(sum(w_i * x_i) + bias) with MSE loss (y_hat - target)**2.

    Must zero out gradients on `weights` and `bias` before calling `loss.backward()`,
    then update `p.data -= lr * p.grad`, and return the scalar float loss before the update.
    """
    # TODO(Kata): Forward -> zero_grad -> backward -> SGD update -> return loss.data
    raise NotImplementedError("Implement train_tiny_mlp_step in exercise.py")
