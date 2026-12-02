"""Stage 0C Reference Solution: 64B Cache Line Simulator, Tiled GEMM & False Sharing Detector."""

from __future__ import annotations

from collections import OrderedDict


def compute_row_major_strides(shape: tuple[int, ...]) -> tuple[int, ...]:
    """Compute C/PyTorch row-major element strides for an arbitrary D-dimensional shape."""
    if not shape or any(d <= 0 for d in shape):
        raise ValueError("shape must be a non-empty tuple of positive integers")
    strides = [1] * len(shape)
    for k in range(len(shape) - 2, -1, -1):
        strides[k] = strides[k + 1] * shape[k + 1]
    return tuple(strides)


def tensor_linear_offset(
    indices: tuple[int, ...],
    strides: tuple[int, ...],
    storage_offset: int = 0,
) -> int:
    """Compute 1D flat storage element offset: storage_offset + sum(i_k * stride_k)."""
    if len(indices) != len(strides):
        raise ValueError("indices and strides must have identical length")
    return storage_offset + sum(i * s for i, s in zip(indices, strides))


class CacheLineSimulator:
    """Set-associative LRU data cache simulator (default 64B Cache Line)."""

    def __init__(self, num_sets: int = 8, ways: int = 8, line_size_bytes: int = 64) -> None:
        if num_sets <= 0 or ways <= 0 or line_size_bytes <= 0:
            raise ValueError("num_sets, ways, and line_size_bytes must be positive")
        self.num_sets = num_sets
        self.ways = ways
        self.line_size_bytes = line_size_bytes
        self._sets: list[OrderedDict[int, None]] = [OrderedDict() for _ in range(num_sets)]
        self.hits = 0
        self.misses = 0

    def access(self, byte_addr: int) -> bool:
        """Simulate a single memory read/write at `byte_addr`. Returns True on hit, False on miss."""
        if byte_addr < 0:
            raise ValueError("byte_addr must be non-negative")
        line_addr = byte_addr // self.line_size_bytes
        set_idx = line_addr % self.num_sets
        tag = line_addr // self.num_sets
        cache_set = self._sets[set_idx]

        if tag in cache_set:
            cache_set.move_to_end(tag)
            self.hits += 1
            return True

        self.misses += 1
        if len(cache_set) >= self.ways:
            cache_set.popitem(last=False)  # Evict LRU way
        cache_set[tag] = None
        return False

    def stats(self) -> dict[str, float | int]:
        total = self.hits + self.misses
        hit_rate = (self.hits / total) if total > 0 else 0.0
        return {
            "hits": self.hits,
            "misses": self.misses,
            "total": total,
            "hit_rate": hit_rate,
            "miss_rate": 1.0 - hit_rate if total > 0 else 0.0,
        }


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
    """Compare 64B cache line miss behavior for row-major vs column-major matrix scans."""
    if order not in ("row", "col"):
        raise ValueError("order must be 'row' or 'col'")
    sim = CacheLineSimulator(num_sets=num_sets, ways=ways, line_size_bytes=line_size_bytes)
    strides = compute_row_major_strides((rows, cols))

    if order == "row":
        for i in range(rows):
            for j in range(cols):
                addr = tensor_linear_offset((i, j), strides) * elem_bytes
                sim.access(addr)
    else:
        for j in range(cols):
            for i in range(rows):
                addr = tensor_linear_offset((i, j), strides) * elem_bytes
                sim.access(addr)

    out = sim.stats()
    out["order"] = order
    return out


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
    """Simulate L1 cache misses for `n x n` GEMM across `ijk`, `ikj`, and 2D/3D `tiled` loops."""
    if mode not in ("ijk", "ikj", "tiled"):
        raise ValueError("mode must be 'ijk', 'ikj', or 'tiled'")
    if block_size <= 0:
        raise ValueError("block_size must be positive")

    sim = CacheLineSimulator(num_sets=num_sets, ways=ways, line_size_bytes=line_size_bytes)
    # Offset B and C by 1 cache line extra padding so base matrices don't artificially self-collide at (0,0)
    mat_bytes = n * n * elem_bytes
    base_a = 0
    base_b = mat_bytes + line_size_bytes
    base_c = base_b + mat_bytes + line_size_bytes

    if mode == "ijk":
        for i in range(n):
            row_a = base_a + i * n * elem_bytes
            row_c = base_c + i * n * elem_bytes
            for j in range(n):
                for k in range(n):
                    sim.access(row_a + k * elem_bytes)            # A[i, k] stride-1
                    sim.access(base_b + (k * n + j) * elem_bytes)  # B[k, j] stride-N (cache killer!)
                sim.access(row_c + j * elem_bytes)                # C[i, j] writeback
    elif mode == "ikj":
        for i in range(n):
            row_a = base_a + i * n * elem_bytes
            row_c = base_c + i * n * elem_bytes
            for k in range(n):
                sim.access(row_a + k * elem_bytes)  # A[i, k] hoisted to register
                row_b = base_b + k * n * elem_bytes
                for j in range(n):
                    sim.access(row_b + j * elem_bytes)  # B[k, j] stride-1
                    sim.access(row_c + j * elem_bytes)  # C[i, j] stride-1
    else:
        for ii in range(0, n, block_size):
            i_end = min(ii + block_size, n)
            for kk in range(0, n, block_size):
                k_end = min(kk + block_size, n)
                for jj in range(0, n, block_size):
                    j_end = min(jj + block_size, n)
                    for i in range(ii, i_end):
                        row_a = base_a + i * n * elem_bytes
                        row_c = base_c + i * n * elem_bytes
                        for k in range(kk, k_end):
                            sim.access(row_a + k * elem_bytes)
                            row_b = base_b + k * n * elem_bytes
                            for j in range(jj, j_end):
                                sim.access(row_b + j * elem_bytes)
                                sim.access(row_c + j * elem_bytes)

    out = sim.stats()
    out["mode"] = mode
    return out


def detect_false_sharing(
    field_offsets: dict[str, int],
    field_sizes: dict[str, int],
    *,
    line_size_bytes: int = 64,
) -> list[tuple[str, str, int]]:
    """Detect pairs of thread-hot fields sharing the same 64B cache line (MESI ping-pong).

    Returns sorted list of `(field_a, field_b, cache_line_index)` with `field_a < field_b`.
    """
    if line_size_bytes <= 0:
        raise ValueError("line_size_bytes must be positive")
    line_to_fields: dict[int, list[str]] = {}
    for name, offset in field_offsets.items():
        if name not in field_sizes or field_sizes[name] <= 0 or offset < 0:
            raise ValueError(f"Invalid offset/size for field {name!r}")
        size = field_sizes[name]
        first_line = offset // line_size_bytes
        last_line = (offset + size - 1) // line_size_bytes
        for line_idx in range(first_line, last_line + 1):
            line_to_fields.setdefault(line_idx, []).append(name)

    conflicts: set[tuple[str, str, int]] = set()
    for line_idx, names in line_to_fields.items():
        sorted_names = sorted(names)
        for i in range(len(sorted_names)):
            for j in range(i + 1, len(sorted_names)):
                conflicts.add((sorted_names[i], sorted_names[j], line_idx))

    return sorted(conflicts)
