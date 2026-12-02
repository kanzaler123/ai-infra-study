"""Production Fault Drills for context-compiler.

Run with:
    python scripts/run-labs.py --node context-compiler --mode bugs
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_timestamp_prefix_cache_thrashing() -> None:
    print("=== Drill 1: Dynamic Timestamp in System Prompt Breaking Prefix KV Cache ===")
    naive_hashes = [
        hashlib.sha256(f"NOW=2026-01-01T12:00:0{t}\nYou are an agent.".encode()).hexdigest()[:16]
        for t in range(5)
    ]
    naive_hit_rate = (len(naive_hashes) - len(set(naive_hashes))) / (len(naive_hashes) - 1)
    print(f"[BUG] Putting live timestamp at system[0] -> prefix cache hit rate = {naive_hit_rate:.0%}")
    assert naive_hit_rate == 0.0

    compiler = solution.ContextCompiler(max_tokens=300)
    static_sys = "You are a deterministic coding agent."
    fixed_hashes = [
        compiler.compile(static_sys, [{"role": "user", "content": f"step {t}"}], dynamic_footer=f"NOW=12:00:0{t}").prefix_hash
        for t in range(5)
    ]
    fixed_hit_rate = (len(fixed_hashes) - len(set(fixed_hashes))) / (len(fixed_hashes) - 1)
    print(f"[FIX] Moving dynamic metadata to tail footer -> prefix cache hit rate = {fixed_hit_rate:.0%}\n")
    assert fixed_hit_rate == 1.0


def drill_2_huge_log_budget_overflow() -> None:
    print("=== Drill 2: 12KB Pytest Log Blowing Context Window Without Externalization ===")
    huge_log = "\n".join(f"test_{i:04d} PASSED" if i != 180 else "test_0180 FAILED AssertionError" for i in range(400))
    naive_tokens = solution.approx_tokens(huge_log)
    print(f"[BUG] Naive raw tool append consumes {naive_tokens} tokens (overflows 300-token budget!).")
    assert naive_tokens > 300

    compiler = solution.ContextCompiler(max_tokens=300, externalize_threshold_chars=120)
    compiled = compiler.compile("SYS", [{"role": "user", "content": "run pytest"}, {"role": "tool", "content": huge_log}])
    assert compiled.total_tokens <= 300
    assert len(compiled.artifact_store) == 1
    handle = next(iter(compiled.artifact_store))
    idx = huge_log.index("FAILED")
    recovered = compiler.read_artifact(handle, max(0, idx - 15), 50)
    assert "FAILED" in recovered
    print(f"[FIX] Externalized to {handle}: compiled_tokens={compiled.total_tokens} <= 300; slice recovery='{recovered.strip()}'")


if __name__ == "__main__":
    drill_1_timestamp_prefix_cache_thrashing()
    drill_2_huge_log_budget_overflow()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
