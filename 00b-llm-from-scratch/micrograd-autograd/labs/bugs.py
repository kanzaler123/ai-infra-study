"""Fault-Injection Drill for micrograd-autograd.

Demonstrates two classic Autograd bugs:
  1. Overwriting child.grad = ... instead of accumulating child.grad += ... on a diamond graph.
  2. Forgetting to zero out parameter gradients between SGD iterations.
"""

from __future__ import annotations

from solution import Value


class BuggyOverwriteValue(Value):
    """Intentionally broken Value that uses '=' instead of '+=' in __add__ and __mul__."""

    def __add__(self, other):
        other_val = other if isinstance(other, Value) else BuggyOverwriteValue(other)
        out = BuggyOverwriteValue(self.data + other_val.data, (self, other_val), "+")

        def _backward():
            self.grad = out.grad  # BUG: overwrites instead of +=
            other_val.grad = out.grad  # BUG: overwrites instead of +=

        out._backward = _backward
        return out

    def __mul__(self, other):
        other_val = other if isinstance(other, Value) else BuggyOverwriteValue(other)
        out = BuggyOverwriteValue(self.data * other_val.data, (self, other_val), "*")

        def _backward():
            self.grad = other_val.data * out.grad  # BUG: overwrites instead of +=
            other_val.grad = self.data * out.grad  # BUG: overwrites instead of +=

        out._backward = _backward
        return out


def main() -> int:
    print("=== Bug 1: Gradient Overwrite ('=') vs Accumulation ('+=') on y = x * x + x ===")
    x_bug = BuggyOverwriteValue(3.0)
    y_bug = x_bug * x_bug + x_bug  # True dy/dx = 2*3 + 1 = 7.0
    y_bug.backward()

    x_ok = Value(3.0)
    y_ok = x_ok * x_ok + x_ok
    y_ok.backward()
    print(f"  [BUGGY] overwrite grad dy/dx = {x_bug.grad:.2f} (lost branch gradient! true = 7.00)")
    print(f"  [FIXED] accum    grad dy/dx = {x_ok.grad:.2f} (exact!)")

    print("\n=== Bug 2: Missing zero_grad() Across Training Steps ===")
    w_bug = Value(0.0)
    bug_losses = []
    for _ in range(12):
        loss = (w_bug - 1.0) ** 2
        # BUG: forgot w_bug.grad = 0.0
        loss.backward()
        w_bug.data -= 0.15 * w_bug.grad
        bug_losses.append(round(loss.data, 4))

    w_ok = Value(0.0)
    ok_losses = []
    for _ in range(12):
        loss = (w_ok - 1.0) ** 2
        w_ok.grad = 0.0  # FIXED: clear stale gradient before backward
        loss.backward()
        w_ok.data -= 0.15 * w_ok.grad
        ok_losses.append(round(loss.data, 4))

    print(f"  [BUGGY] no zero_grad losses (oscillates): {bug_losses[:8]} ... final={bug_losses[-1]}")
    print(f"  [FIXED] w/ zero_grad losses (smooth)    : {ok_losses[:8]} ... final={ok_losses[-1]}")

    print("\n[DRILL OK] Observed diamond gradient overwrite and stale gradient accumulation bugs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
