"""Fault-Injection Drill for `torch-compile-stack`.

Demonstrates two real production `torch.compile` failure modes:
  1. Silent Graph Break via `.item()` data-dependent branching (fragments graph & destroys fusion).
  2. Static-shape recompilation thrash on variable-length LLM sequences vs symbolic `SymInt` + 0/1 rule.

Run directly:
    python scripts/run-labs.py --node torch-compile-stack --mode bugs
"""

from __future__ import annotations

import torch
from solution import detect_recompilation_thrash, inspect_dynamo_graph_breaks


def drill_silent_graph_break() -> None:
    print("=== [Bug 1] Silent Graph Break via `.item()` vs Branchless `torch.where` ===")

    def buggy_norm_gate(x: torch.Tensor, scale: torch.Tensor) -> torch.Tensor:
        h = x * scale + 0.1
        # BUG: forces D2H sync & breaks TorchDynamo graph right in the middle of a fusible chain!
        if h.mean().item() > 0.0:
            return torch.nn.functional.gelu(h)
        return torch.relu(h)

    def fixed_norm_gate(x: torch.Tensor, scale: torch.Tensor) -> torch.Tensor:
        h = x * scale + 0.1
        # FIX: keep predicate inside the FX graph using torch.where
        return torch.where(h.mean() > 0.0, torch.nn.functional.gelu(h), torch.relu(h))

    x = torch.randn(4, 16)
    s = torch.ones(16)
    bad = inspect_dynamo_graph_breaks(buggy_norm_gate, x, s)
    good = inspect_dynamo_graph_breaks(fixed_norm_gate, x, s)

    print(
        f"  BUGGY `.item()` branch : graphs={bad['graph_count']}, "
        f"breaks={bad['graph_break_count']} ({bad['break_reasons'][0].splitlines()[0]})"
    )
    print(
        f"  FIXED `torch.where`    : graphs={good['graph_count']}, "
        f"breaks={good['graph_break_count']}, fullgraph={good['is_fullgraph']}\n"
    )
    assert bad["graph_break_count"] >= 1 and good["is_fullgraph"]


def drill_recompilation_thrash() -> None:
    print("=== [Bug 2] Variable-Length Sequence Recompilation Thrash & 0/1 Specialization ===")
    # Typical online LLM decode/prefill trace with varying batch and seq_len
    trace = [
        (1, 128),
        (1, 131),
        (1, 145),
        (4, 128),
        (4, 192),
        (8, 256),
        (8, 512),
        (16, 768),
        (16, 1024),
        (1, 2048),
    ]
    static_stats = detect_recompilation_thrash(trace, dynamic_dims=None)
    dynamic_stats = detect_recompilation_thrash(trace, dynamic_dims={0, 1})

    print(
        f"  BUGGY static shapes (dynamic=False) : {static_stats['compile_count']} compiles / "
        f"{static_stats['cache_hits']} cache hits -> hits recompile_limit=8 & falls back to Eager!"
    )
    print(
        f"  FIXED dynamic SymInt (dims={{0, 1}}) : {dynamic_stats['compile_count']} compiles / "
        f"{dynamic_stats['cache_hits']} cache hits (only 2: batch=1 specialized + batch>=2 SymInt)\n"
    )
    assert static_stats["compile_count"] == len(trace)
    assert dynamic_stats["compile_count"] == 2 and dynamic_stats["cache_hits"] == len(trace) - 2


if __name__ == "__main__":
    drill_silent_graph_break()
    drill_recompilation_thrash()
    print("All torch-compile-stack fault-injection drills observed and verified.")
