"""Fault-Injection Drill for `cpp-memory-cache`.

Demonstrates two iconic hardware cache traps without needing a C++ compiler:
  1. Power-of-2 stride Set-Associativity Conflict Miss (`N=64` vs `N=67` column scan) + GEMM `i-j-k` thrashing.
  2. Multi-threaded False Sharing (two adjacent `int64` counters colliding on Cache Line 0 vs `alignas(64)`).

Run directly:
    python scripts/run-labs.py --node cpp-memory-cache --mode bugs
"""

from __future__ import annotations

from solution import detect_false_sharing, simulate_gemm_cache, simulate_matrix_traversal


def drill_power_of_two_conflict_and_gemm_thrash() -> None:
    print("=== [Bug 1] Power-of-2 Stride Conflict Miss (`cols=128` vs `cols=144`) & GEMM `i-j-k` ===")
    # 8 sets * 64B = 512B per way. A row of 128 floats = 512B (8 lines) -> EVERY row's col 0 maps to Set 0!
    # Padding by +1 cache line (cols=144, 9 lines/row, gcd(9,8)=1) spreads rows evenly across all 8 sets!
    pow2 = simulate_matrix_traversal(16, 128, order="col", num_sets=8, ways=4)
    padded = simulate_matrix_traversal(16, 144, order="col", num_sets=8, ways=4)
    print(f"  BUGGY cols=128 (power-of-2 stride) col-scan miss_rate = {pow2['miss_rate']*100:5.1f}% ({pow2['misses']} misses)")
    print(f"  FIXED cols=144 (+1 line padding)   col-scan miss_rate = {padded['miss_rate']*100:5.1f}% ({padded['misses']} misses)")
    assert pow2["miss_rate"] == 1.0
    assert padded["miss_rate"] < 0.10

    ijk = simulate_gemm_cache(64, mode="ijk", num_sets=8, ways=8)
    tiled = simulate_gemm_cache(64, mode="tiled", block_size=16, num_sets=8, ways=8)
    print(f"  GEMM 64x64 i-j-k misses = {ijk['misses']:6d} vs tiled(B=16) misses = {tiled['misses']:5d} ({ijk['misses']/tiled['misses']:.1f}x fewer!)\n")
    assert ijk["misses"] > tiled["misses"] * 20


def drill_false_sharing_layout() -> None:
    print("=== [Bug 2] False Sharing: adjacent per-thread counters colliding in 64B Cache Line ===")
    # struct BadCounters { int64_t t0; int64_t t1; int64_t t2; int64_t t3; };
    bad_offsets = {"t0": 0, "t1": 8, "t2": 16, "t3": 24}
    sizes = {"t0": 8, "t1": 8, "t2": 8, "t3": 8}
    bad_conflicts = detect_false_sharing(bad_offsets, sizes)

    # struct alignas(64) GoodCounters { ... };
    good_offsets = {"t0": 0, "t1": 64, "t2": 128, "t3": 192}
    good_conflicts = detect_false_sharing(good_offsets, sizes)

    print(f"  BUGGY packed struct   : {len(bad_conflicts)} colliding thread pairs on Line 0 -> MESI ping-pong!")
    print(f"  FIXED alignas(64)     : {len(good_conflicts)} colliding pairs -> linear multicore scaling!")
    assert len(bad_conflicts) == 6
    assert len(good_conflicts) == 0


if __name__ == "__main__":
    drill_power_of_two_conflict_and_gemm_thrash()
    drill_false_sharing_layout()
    print("\nAll cpp-memory-cache fault-injection drills observed and verified.")
