"""Stage 0C Kata Exercise: Virtual-to-Physical Page Table MMU, CoW & OOM Diagnostics.

Run tests (starts RED until you implement the TODOs):
    python scripts/run-labs.py --node linux-process-mem
Compare with reference solution:
    python scripts/run-labs.py --node linux-process-mem --mode solution
Run fault-injection drill:
    python scripts/run-labs.py --node linux-process-mem --mode bugs
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ProcessMemInfo:
    pid: int
    name: str
    rss_mb: float
    shared_mb: float = 0.0
    oom_score_adj: int = 0
    num_sharers: int = 1


class PageTableMMU:
    """Software simulator of Linux demand paging, virtual-to-physical translation, and fork() CoW.

    Requirements:
    - `mmap_anonymous(va_start, size_bytes, *, writable=True) -> int`:
      Validate page alignment & non-overlap, reserve VMA (`vsz_bytes` grows), do NOT allocate physical pages yet.
    - `translate(va, *, write=False) -> dict`:
      Raise `PermissionError` if `va` is unmapped or writing to read-only VMA.
      Split `vpn, offset = divmod(va, self.page_size)`.
      If `vpn` not resident: allocate physical frame (`minor_faults += 1`, `fault="minor_demand_page"`).
      If `write` and PTE has `cow=True`: allocate private frame (`minor_faults += 1`, `cow_faults += 1`, `fault="cow"`).
      Return `{"va", "pa", "vpn", "pfn", "offset", "fault"}` where `pa = pfn * page_size + offset`.
    - `fork_cow() -> PageTableMMU`:
      Return a child MMU sharing VMAs and physical frames (`pfn`) with writable resident pages marked `cow=True`
      on BOTH parent and child (zero new physical frames allocated until either side writes!).
    - `memory_stats() -> dict[str, int]`:
      Return `{"vsz_bytes", "rss_bytes", "resident_pages", "minor_faults", "cow_faults"}`.
    """

    def __init__(self, page_size: int = 4096) -> None:
        self.page_size = page_size
        self.minor_faults = 0
        self.cow_faults = 0

    def mmap_anonymous(self, va_start: int, size_bytes: int, *, writable: bool = True) -> int:
        # TODO(Kata): Reserve aligned VMA without allocating physical page frames.
        raise NotImplementedError("TODO(Kata): implement PageTableMMU.mmap_anonymous()")

    def translate(self, va: int, *, write: bool = False) -> dict:
        # TODO(Kata): Implement VA->PA translation with demand paging and CoW fault handling.
        raise NotImplementedError("TODO(Kata): implement PageTableMMU.translate()")

    def fork_cow(self) -> "PageTableMMU":
        # TODO(Kata): Clone page table entries with CoW sharing of physical frames.
        raise NotImplementedError("TODO(Kata): implement PageTableMMU.fork_cow()")

    def memory_stats(self) -> dict[str, int]:
        # TODO(Kata): Return VSZ, RSS, resident_pages, minor_faults, and cow_faults.
        raise NotImplementedError("TODO(Kata): implement PageTableMMU.memory_stats()")


def compute_pss_mb(proc: ProcessMemInfo) -> float:
    """Compute Proportional Set Size: `(rss_mb - shared_mb) + shared_mb / num_sharers`."""
    # TODO(Kata): Validate inputs and compute proportional shared memory footprint.
    raise NotImplementedError("TODO(Kata): implement compute_pss_mb()")


def diagnose_oom_candidates(
    processes: list[ProcessMemInfo],
    total_ram_mb: float,
    memory_limit_mb: float | None = None,
) -> dict:
    """Evaluate process PSS memory budget and rank Linux OOM Killer candidates.

    Rules:
    - `oom_score_adj <= -1000` => immune (excluded from killable candidates).
    - Otherwise `oom_score = max(0, min(1000, round((rss_mb / total_ram_mb) * 1000) + oom_score_adj))`.
    - Sort killable candidates by `(-oom_score, -rss_mb, pid)`.
    - `over_budget = total_pss_mb > (memory_limit_mb or total_ram_mb)`.
    - If `over_budget` and a killable candidate exists, select top candidate with `exit_code = 137`; else `0`.
    """
    # TODO(Kata): Compute total RSS/PSS, OOM scores, victim selection, and exit code 137.
    raise NotImplementedError("TODO(Kata): implement diagnose_oom_candidates()")
