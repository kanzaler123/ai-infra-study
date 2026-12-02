"""Stage 0C Reference Solution: Virtual-to-Physical Page Table MMU, CoW & OOM Diagnostics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class _VMA:
    start: int
    end: int
    writable: bool = True


@dataclass
class _PTE:
    pfn: int
    writable: bool = True
    cow: bool = False


class _FrameAllocator:
    """Shared physical page frame allocator across parent/child processes."""

    def __init__(self) -> None:
        self._next_pfn = 0

    def alloc(self) -> int:
        pfn = self._next_pfn
        self._next_pfn += 1
        return pfn


class PageTableMMU:
    """Software simulator of Linux demand paging, virtual-to-physical translation, and fork() CoW."""

    def __init__(self, page_size: int = 4096, _allocator: _FrameAllocator | None = None) -> None:
        if page_size <= 0 or (page_size & (page_size - 1)) != 0:
            raise ValueError("page_size must be a positive power of two")
        self.page_size = page_size
        self._allocator = _allocator if _allocator is not None else _FrameAllocator()
        self._vmas: list[_VMA] = []
        self._pte: dict[int, _PTE] = {}
        self.minor_faults: int = 0
        self.cow_faults: int = 0

    def mmap_anonymous(self, va_start: int, size_bytes: int, *, writable: bool = True) -> int:
        """Reserve a virtual memory area (VMA) without allocating physical frames (Demand Paging)."""
        if va_start < 0 or va_start % self.page_size != 0:
            raise ValueError("va_start must be non-negative and page-aligned")
        if size_bytes <= 0:
            raise ValueError("size_bytes must be > 0")

        num_pages = (size_bytes + self.page_size - 1) // self.page_size
        aligned_size = num_pages * self.page_size
        va_end = va_start + aligned_size

        for existing in self._vmas:
            if not (va_end <= existing.start or va_start >= existing.end):
                raise ValueError(f"VMA overlap with existing range [{existing.start:#x}, {existing.end:#x})")

        self._vmas.append(_VMA(start=va_start, end=va_end, writable=writable))
        return aligned_size

    def _find_vma(self, va: int) -> _VMA | None:
        for vma in self._vmas:
            if vma.start <= va < vma.end:
                return vma
        return None

    def translate(self, va: int, *, write: bool = False) -> dict:
        """Translate virtual address `va` to physical address, triggering demand paging or CoW."""
        vma = self._find_vma(va)
        if vma is None:
            raise PermissionError(f"SIGSEGV: unmapped virtual address {va:#x}")
        if write and not vma.writable:
            raise PermissionError(f"SIGSEGV: write to read-only mapping at {va:#x}")

        vpn, offset = divmod(va, self.page_size)
        fault_type: str | None = None

        if vpn not in self._pte:
            pfn = self._allocator.alloc()
            self._pte[vpn] = _PTE(pfn=pfn, writable=vma.writable, cow=False)
            self.minor_faults += 1
            fault_type = "minor_demand_page"
        elif write and self._pte[vpn].cow:
            # Copy-on-Write: break sharing and allocate a private physical frame
            new_pfn = self._allocator.alloc()
            self._pte[vpn] = _PTE(pfn=new_pfn, writable=True, cow=False)
            self.minor_faults += 1
            self.cow_faults += 1
            fault_type = "cow"

        pte = self._pte[vpn]
        pa = pte.pfn * self.page_size + offset
        return {
            "va": va,
            "pa": pa,
            "vpn": vpn,
            "pfn": pte.pfn,
            "offset": offset,
            "fault": fault_type,
        }

    def fork_cow(self) -> "PageTableMMU":
        """Clone address space with Linux Copy-on-Write semantics (zero new physical frames initially)."""
        child = PageTableMMU(page_size=self.page_size, _allocator=self._allocator)
        child._vmas = [_VMA(v.start, v.end, v.writable) for v in self._vmas]
        for vpn, pte in self._pte.items():
            if pte.writable:
                pte.cow = True
            child._pte[vpn] = _PTE(pfn=pte.pfn, writable=pte.writable, cow=pte.cow)
        return child

    def memory_stats(self) -> dict[str, int]:
        """Return VSZ, RSS, resident page count, and fault counters."""
        vsz = sum(v.end - v.start for v in self._vmas)
        rss = len(self._pte) * self.page_size
        return {
            "vsz_bytes": vsz,
            "rss_bytes": rss,
            "resident_pages": len(self._pte),
            "minor_faults": self.minor_faults,
            "cow_faults": self.cow_faults,
        }


@dataclass
class ProcessMemInfo:
    pid: int
    name: str
    rss_mb: float
    shared_mb: float = 0.0
    oom_score_adj: int = 0
    num_sharers: int = 1


def compute_pss_mb(proc: ProcessMemInfo) -> float:
    """Proportional Set Size: Private + Shared / num_sharers."""
    if proc.rss_mb < 0 or proc.shared_mb < 0 or proc.shared_mb > proc.rss_mb:
        raise ValueError("Invalid rss_mb / shared_mb values")
    if proc.num_sharers < 1:
        raise ValueError("num_sharers must be >= 1")
    private_mb = proc.rss_mb - proc.shared_mb
    return private_mb + (proc.shared_mb / proc.num_sharers)


def diagnose_oom_candidates(
    processes: list[ProcessMemInfo],
    total_ram_mb: float,
    memory_limit_mb: float | None = None,
) -> dict:
    """Evaluate process PSS memory budget and rank Linux OOM Killer candidates.

    Linux OOM score model:
      - If `oom_score_adj <= -1000`: process is immune (`unkillable=True`, `oom_score=0`).
      - Otherwise: `oom_score = clamp(0, 1000, round((rss_mb / total_ram_mb) * 1000) + oom_score_adj)`.
      - Budget check compares `total_pss_mb` (true physical footprint!) against `limit_mb`.
      - If `over_budget` and killable candidates exist, highest-score candidate is killed with exit code 137.
    """
    if total_ram_mb <= 0:
        raise ValueError("total_ram_mb must be > 0")
    limit_mb = total_ram_mb if memory_limit_mb is None else memory_limit_mb
    if limit_mb <= 0:
        raise ValueError("memory_limit_mb must be > 0")

    total_rss = 0.0
    total_pss = 0.0
    candidates: list[dict] = []

    for proc in processes:
        pss = compute_pss_mb(proc)
        total_rss += proc.rss_mb
        total_pss += pss

        if proc.oom_score_adj <= -1000:
            score = 0
            unkillable = True
        else:
            base = round((proc.rss_mb / total_ram_mb) * 1000)
            score = max(0, min(1000, base + proc.oom_score_adj))
            unkillable = False

        if not unkillable:
            candidates.append(
                {
                    "pid": proc.pid,
                    "name": proc.name,
                    "rss_mb": proc.rss_mb,
                    "pss_mb": round(pss, 3),
                    "oom_score": score,
                }
            )

    candidates.sort(key=lambda item: (-item["oom_score"], -item["rss_mb"], item["pid"]))
    over_budget = total_pss > limit_mb
    victim = candidates[0] if (over_budget and candidates) else None

    return {
        "total_rss_mb": round(total_rss, 3),
        "total_pss_mb": round(total_pss, 3),
        "limit_mb": limit_mb,
        "over_budget": over_budget,
        "victim_pid": victim["pid"] if victim else None,
        "victim_name": victim["name"] if victim else None,
        "exit_code": 137 if victim else 0,
        "ranked_candidates": candidates,
    }
