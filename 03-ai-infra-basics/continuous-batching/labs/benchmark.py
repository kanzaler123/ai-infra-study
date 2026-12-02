"""Benchmark: Compare Static vs Continuous vs Chunked Prefill across skewed lengths."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "solution")
mod = importlib.import_module(TARGET)
RequestSpec = mod.RequestSpec
run_continuous_batching = mod.run_continuous_batching
run_static_batching = mod.run_static_batching


def main() -> None:
    reqs = [
        RequestSpec("short-1", 0, 4, 2),
        RequestSpec("long-1", 0, 32, 24),
        RequestSpec("short-2", 1, 8, 3),
        RequestSpec("med-1", 2, 16, 10),
        RequestSpec("short-3", 3, 4, 2),
        RequestSpec("long-2", 4, 24, 18),
    ]
    print(f"Target: {TARGET}")
    s = run_static_batching(reqs, max_batch=3)
    c = run_continuous_batching(reqs, max_batch=3)
    cp = run_continuous_batching(reqs, max_batch=3, chunk_budget=8)
    for name, r in [("Static", s), ("Continuous", c), ("Continuous+Chunked(8)", cp)]:
        print(f"{name:<22} | steps={r.total_steps:>2} | util={r.utilization*100:>5.1f}% | max_step_tokens={r.max_tokens_in_step}")


if __name__ == "__main__":
    main()
