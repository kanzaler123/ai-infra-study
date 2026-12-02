"""Stage 0C Kata Exercise: 64B Cache Line Simulator, Tiled GEMM & False Sharing Detector.

Run tests (starts RED until you implement the TODOs):
    python scripts/run-labs.py --node cpp-memory-cache
Compare with reference solution:
    python scripts/run-labs.py --node cpp-memory-cache --mode solution
Run fault-injection drill:
    python scripts/run-labs.py --node cpp-memory-cache --mode bugs
"""

from __future__ import annotations

from collections import OrderedDict


def compute_row_major_strides(shape: tuple[int, ...]) -> tuple[int, ...]:
    """Compute C/PyTorch row-major element strides for an arbitrary D-dimensional shape.

    Example: `(2, 3, 4)` -> `(12, 4, 1)`. Raise `ValueError` on empty/non-positive dims.
    """
    # TODO(Kata): Compute suffix products for row-major strides.
    raise NotImplementedError("TODO(Kata): implement compute_row_major_strides()")


def tensor_linear_offset(
    indices: tuple[int, ...],
    strides: tuple[int, ...],
    storage_offset: int = 0,
) -> int:
    """Compute 1D flat storage element offset: `storage_offset + sum(i_k * stride_k)`."""
    # TODO(Kata): Validate equal rank and return linear offset.
    raise NotImplementedError("TODO(Kata): implement tensor_linear_offset()")


class CacheLineSimulator:
    """Set-associative LRU data cache simulator (default 64B Cache Line).

    Address mapping:
      - `line_addr = byte_addr // line_size_bytes`
      - `set_idx   = line_addr % num_sets`
      - `tag       = line_addr // num_sets`
    Maintain an LRU OrderedDict per set with capacity `ways`.
    """

    def __init__(self, num_sets: int = 8, ways: int = 8, line_size_bytes: int = 64) -> None:
        self.num_sets = num_sets
        self.ways = ways
        self.line_size_bytes = line_size_bytes
        self.hits = 0
        self.misses = 0

    def access(self, byte_addr: int) -> bool:
        """Simulate a single memory access at `byte_addr`. Return True on hit, False on miss."""
        # TODO(Kata): Implement set-associative LRU lookup, promotion, and eviction.
        raise NotImplementedError("TODO(Kata): implement CacheLineSimulator.access()")

    def stats(self) -> dict[str, float | int]:
        """Return `{'hits', 'misses', 'total', 'hit_rate', 'miss_rate'}`."""
        # TODO(Kata): Compute hit_rate and miss_rate from self.hits and self.misses.
        raise NotImplementedError("TODO(Kata): implement CacheLineSimulator.stats()")


def simulate_matrix_traversal(
    rows: int,
    cols: int,
    order: str = "row",
    *,
    elem_bytes: int = 4,
    num_sets: int = 8,
    ways: int = 4,
    line_size_bytes: int = 64,
) -> dict[str, float | int | str]:
    """Simulate 64B cache misses when scanning a `(rows, cols)` row-major matrix in 'row' or 'col' order."""
    # TODO(Kata): Traverse coordinates in row or col order and feed byte addresses to CacheLineSimulator.
    raise NotImplementedError("TODO(Kata): implement simulate_matrix_traversal()")


def simulate_gemm_cache(
    n: int,
    mode: str = "ijk",
    *,
    block_size: int = 8,
    elem_bytes: int = 4,
    num_sets: int = 8,
    ways: int = 4,
    line_size_bytes: int = 64,
) -> dict[str, float | int | str]:
    """Simulate L1 cache misses for `n x n` GEMM across `ijk`, `ikj`, and 2D/3D `tiled` modes."""
    # TODO(Kata): Simulate memory access sequences for 'ijk', 'ikj', and blocked 'tiled' GEMM.
    raise NotImplementedError("TODO(Kata): implement simulate_gemm_cache()")


def detect_false_sharing(
    field_offsets: dict[str, int],
    field_sizes: dict[str, int],
    *,
    line_size_bytes: int = 64,
) -> list[tuple[str, str, int]]:
    """Detect all pairs `(field_a, field_b, cache_line_idx)` (`field_a < field_b`) sharing a cache line.

    A field at `[offset, offset + size)` spans lines `offset // L` through `(offset + size - 1) // L`.
    """
    # TODO(Kata): Group fields by spanned cache line indices and report conflicting pairs.
    raise NotImplementedError("TODO(Kata): implement detect_false_sharing()")
