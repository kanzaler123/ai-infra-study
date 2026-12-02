"""Fault-Injection Drill for `linux-process-mem`.

Demonstrates two real Linux memory pitfalls in AI training/inference:
  1. PyTorch DataLoader `fork()` CoW memory explosion (modifying Python refcounts dirties shared pages).
  2. Summing `RSS` instead of `PSS` across TP workers sharing `mmap` weights -> false OOM panic,
     plus ignoring `oom_score_adj=-1000` protection.

Run directly:
    python scripts/run-labs.py --node linux-process-mem --mode bugs
"""

from __future__ import annotations

from solution import PageTableMMU, ProcessMemInfo, diagnose_oom_candidates


def drill_dataloader_fork_cow_explosion() -> None:
    print("=== [Bug 1] DataLoader `fork()` Copy-on-Write explosion when touching shared Python objects ===")
    parent = PageTableMMU(page_size=4096)
    num_pages = 32
    parent.mmap_anonymous(0x100000, num_pages * 4096, writable=True)
    for p in range(num_pages):
        parent.translate(0x100000 + p * 4096, write=True)

    # Fork 4 DataLoader workers
    workers = [parent.fork_cow() for _ in range(4)]

    # Case A (GOOD - NumPy/mmap read-only): zero writes -> all 5 processes share the exact same 32 frames
    unique_frames_readonly = {
        parent.translate(0x100000 + p * 4096, write=False)["pfn"] for p in range(num_pages)
    }
    for w in workers:
        for p in range(num_pages):
            unique_frames_readonly.add(w.translate(0x100000 + p * 4096, write=False)["pfn"])

    # Case B (BUG - Python list/dict ob_refcnt increments = writes on EVERY accessed page!)
    unique_frames_cow_storm = {
        parent.translate(0x100000 + p * 4096, write=False)["pfn"] for p in range(num_pages)
    }
    total_cow_faults = 0
    for w in workers:
        for p in range(num_pages):
            res = w.translate(0x100000 + p * 4096, write=True)
            unique_frames_cow_storm.add(res["pfn"])
        total_cow_faults += w.memory_stats()["cow_faults"]

    print(f"  GOOD (read-only mmap/NumPy): physical frames used = {len(unique_frames_readonly)} (1.0x)")
    print(
        f"  BUG  (fork + Python refcnt): physical frames used = {len(unique_frames_cow_storm)} "
        f"({len(unique_frames_cow_storm)/num_pages:.1f}x, {total_cow_faults} CoW faults -> host OOM 137!)\n"
    )
    assert len(unique_frames_readonly) == num_pages
    assert len(unique_frames_cow_storm) == num_pages * 5


def drill_rss_sum_illusion_and_oom_score() -> None:
    print("=== [Bug 2] Summing RSS across 8 TP workers sharing 14 GB safetensors mmap ===")
    # 8 TP ranks each mmap the SAME 14,000 MB safetensors file + 1,000 MB private heap
    workers = [
        ProcessMemInfo(pid=1000 + i, name=f"tp-rank-{i}", rss_mb=15000.0, shared_mb=14000.0, num_sharers=8)
        for i in range(8)
    ]
    report = diagnose_oom_candidates(workers, total_ram_mb=64000.0, memory_limit_mb=48000.0)
    print(f"  BUGGY naive sum(RSS) = {report['total_rss_mb']:8.1f} MB  <- looks like 120 GB OOM on 64 GB host!")
    print(f"  FIXED true  sum(PSS) = {report['total_pss_mb']:8.1f} MB  <- actual physical RAM is only 22 GB (safe!)")
    assert report["total_rss_mb"] > 64000.0
    assert report["total_pss_mb"] == 22000.0
    assert not report["over_budget"]


if __name__ == "__main__":
    drill_dataloader_fork_cow_explosion()
    drill_rss_sum_illusion_and_oom_score()
    print("\nAll linux-process-mem fault-injection drills observed and verified.")
