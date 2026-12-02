"""Reference Solution: Scalar Autograd Engine (micrograd from scratch)."""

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
        other_val = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other_val.data, (self, other_val), "+")

        def _backward() -> None:
            self.grad += out.grad
            other_val.grad += out.grad

        out._backward = _backward
        return out

    def __radd__(self, other: "Value | float | int") -> "Value":
        return self + other

    def __mul__(self, other: "Value | float | int") -> "Value":
        other_val = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other_val.data, (self, other_val), "*")

        def _backward() -> None:
            self.grad += other_val.data * out.grad
            other_val.grad += self.data * out.grad

        out._backward = _backward
        return out

    def __rmul__(self, other: "Value | float | int") -> "Value":
        return self * other

    def __pow__(self, other: int | float) -> "Value":
        if not isinstance(other, (int, float)):
            raise TypeError("Only int/float exponents are supported.")
        out = Value(self.data**other, (self,), f"**{other}")

        def _backward() -> None:
            self.grad += (other * (self.data ** (other - 1))) * out.grad

        out._backward = _backward
        return out

    def __neg__(self) -> "Value":
        return self * -1.0

    def __sub__(self, other: "Value | float | int") -> "Value":
        return self + (-other)

    def __rsub__(self, other: "Value | float | int") -> "Value":
        return Value(other) + (-self)

    def __truediv__(self, other: "Value | float | int") -> "Value":
        return self * (other**-1)

    def __rtruediv__(self, other: "Value | float | int") -> "Value":
        return Value(other) * (self**-1)

    def relu(self) -> "Value":
        out = Value(self.data if self.data > 0.0 else 0.0, (self,), "ReLU")

        def _backward() -> None:
            self.grad += (1.0 if out.data > 0.0 else 0.0) * out.grad

        out._backward = _backward
        return out

    def tanh(self) -> "Value":
        t = math.tanh(self.data)
        out = Value(t, (self,), "tanh")

        def _backward() -> None:
            self.grad += (1.0 - t * t) * out.grad

        out._backward = _backward
        return out

    def exp(self) -> "Value":
        e = math.exp(self.data)
        out = Value(e, (self,), "exp")

        def _backward() -> None:
            self.grad += e * out.grad

        out._backward = _backward
        return out

    def backward(self) -> None:
        """Run reverse-mode autodiff via post-order DFS topological sort."""
        topo: list[Value] = []
        visited: set[Value] = set()

        def build_topo(v: Value) -> None:
            if v not in visited:
                visited.add(v)
                for child in v._prev:
                    build_topo(child)
                topo.append(v)

        build_topo(self)
        self.grad = 1.0
        for node in reversed(topo):
            node._backward()


def numerical_grad(fn: Callable[[list[float]], float], xs: list[float], eps: float = 1e-5) -> list[float]:
    """Estimate partial derivatives via central finite differences."""
    grads: list[float] = []
    for i in range(len(xs)):
        x_plus = list(xs)
        x_minus = list(xs)
        x_plus[i] += eps
        x_minus[i] -= eps
        grads.append((fn(x_plus) - fn(x_minus)) / (2.0 * eps))
    return grads


def train_tiny_mlp_step(
    weights: list[Value],
    bias: Value,
    x: list[float],
    target: float,
    lr: float,
) -> float:
    """Perform one SGD step on a single tanh neuron with MSE loss."""
    if len(weights) != len(x):
        raise ValueError("weights and x must have the same length.")
    act = bias
    for w, xi in zip(weights, x):
        act = act + w * xi
    y_hat = act.tanh()
    loss = (y_hat - target) ** 2

    for w in weights:
        w.grad = 0.0
    bias.grad = 0.0

    loss.backward()

    for w in weights:
        w.data -= lr * w.grad
    bias.data -= lr * bias.grad
    return loss.data
