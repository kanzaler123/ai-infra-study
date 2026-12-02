import importlib
import os
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
PageTableMMU = mod.PageTableMMU
ProcessMemInfo = mod.ProcessMemInfo
compute_pss_mb = mod.compute_pss_mb
diagnose_oom_candidates = mod.diagnose_oom_candidates


class TestLinuxProcessMem(unittest.TestCase):
    def test_demand_paging_vsz_vs_rss_and_translation(self):
        mmu = PageTableMMU(page_size=4096)
        aligned = mmu.mmap_anonymous(0x10000, 1024 * 1024)  # 1 MiB VMA
        self.assertEqual(aligned, 1024 * 1024)

        stats0 = mmu.memory_stats()
        self.assertEqual(stats0["vsz_bytes"], 1024 * 1024)
        self.assertEqual(stats0["rss_bytes"], 0)
        self.assertEqual(stats0["minor_faults"], 0)

        # First touch inside page 0 -> minor demand-page fault
        r1 = mmu.translate(0x10042, write=True)
        self.assertEqual(r1["fault"], "minor_demand_page")
        self.assertEqual(r1["offset"], 0x42)
        self.assertEqual(r1["pa"], r1["pfn"] * 4096 + 0x42)

        # Second touch inside the SAME page -> hit, no new page allocated
        r2 = mmu.translate(0x10FFF, write=False)
        self.assertIsNone(r2["fault"])
        self.assertEqual(r2["pfn"], r1["pfn"])

        stats1 = mmu.memory_stats()
        self.assertEqual(stats1["rss_bytes"], 4096)
        self.assertEqual(stats1["minor_faults"], 1)

    def test_segfault_on_unmapped_or_readonly_write(self):
        mmu = PageTableMMU(page_size=4096)
        mmu.mmap_anonymous(0x20000, 4096, writable=False)

        # Reading read-only page succeeds
        r = mmu.translate(0x20010, write=False)
        self.assertEqual(r["fault"], "minor_demand_page")

        # Writing read-only page triggers SIGSEGV (PermissionError)
        with self.assertRaises(PermissionError):
            mmu.translate(0x20010, write=True)

        # Accessing unmapped VA triggers SIGSEGV
        with self.assertRaises(PermissionError):
            mmu.translate(0x90000, write=False)

    def test_fork_cow_shares_frames_until_write(self):
        parent = PageTableMMU(page_size=4096)
        parent.mmap_anonymous(0x10000, 8192, writable=True)
        p0 = parent.translate(0x10000, write=True)
        p1 = parent.translate(0x11000, write=True)

        child = parent.fork_cow()
        # Read in child shares exact physical frame with zero CoW fault
        c0_read = child.translate(0x10008, write=False)
        self.assertEqual(c0_read["pfn"], p0["pfn"])
        self.assertIsNone(c0_read["fault"])

        # Write in child breaks CoW only on page 0; page 1 stays shared!
        c0_write = child.translate(0x10008, write=True)
        self.assertEqual(c0_write["fault"], "cow")
        self.assertNotEqual(c0_write["pfn"], p0["pfn"])
        self.assertEqual(child.memory_stats()["cow_faults"], 1)

        c1_read = child.translate(0x11004, write=False)
        self.assertEqual(c1_read["pfn"], p1["pfn"])

    def test_pss_accounting_and_oom_killer_selection(self):
        # 4 workers mmap-sharing a 12,000 MB safetensors model + small private heaps
        workers = [
            ProcessMemInfo(pid=101, name="sshd", rss_mb=500.0, shared_mb=0.0, oom_score_adj=-1000),
            ProcessMemInfo(pid=201, name="tp-rank-0", rss_mb=13000.0, shared_mb=12000.0, oom_score_adj=0, num_sharers=4),
            ProcessMemInfo(pid=202, name="tp-rank-1", rss_mb=13000.0, shared_mb=12000.0, oom_score_adj=0, num_sharers=4),
            ProcessMemInfo(pid=203, name="tp-rank-2", rss_mb=13000.0, shared_mb=12000.0, oom_score_adj=0, num_sharers=4),
            ProcessMemInfo(pid=204, name="tp-rank-3", rss_mb=13000.0, shared_mb=12000.0, oom_score_adj=0, num_sharers=4),
        ]
        # True PSS per worker = 1000 private + 12000/4 shared = 4000 MB; total PSS = 16500 MB (vs RSS sum 52500 MB!)
        self.assertAlmostEqual(compute_pss_mb(workers[1]), 4000.0, places=3)

        ok_report = diagnose_oom_candidates(workers, total_ram_mb=32000.0, memory_limit_mb=20000.0)
        self.assertFalse(ok_report["over_budget"])
        self.assertEqual(ok_report["exit_code"], 0)
        self.assertIsNone(ok_report["victim_pid"])
        self.assertAlmostEqual(ok_report["total_pss_mb"], 16500.0, places=2)
        self.assertAlmostEqual(ok_report["total_rss_mb"], 52500.0, places=2)

    def test_oom_score_adj_immunity_and_victim_exit_137(self):
        procs = [
            ProcessMemInfo(pid=1, name="critical-db", rss_mb=20000.0, oom_score_adj=-1000),  # immune!
            ProcessMemInfo(pid=42, name="vllm-engine", rss_mb=8000.0, oom_score_adj=-200),
            ProcessMemInfo(pid=99, name="rogue-loader", rss_mb=6000.0, oom_score_adj=300),
        ]
        report = diagnose_oom_candidates(procs, total_ram_mb=32000.0, memory_limit_mb=24000.0)
        self.assertTrue(report["over_budget"])
        self.assertEqual(report["exit_code"], 137)
        self.assertEqual(report["victim_pid"], 99)
        self.assertEqual(report["victim_name"], "rogue-loader")
        # Ensure oom_score_adj=-1000 process is never in ranked_candidates
        self.assertNotIn(1, [c["pid"] for c in report["ranked_candidates"]])


if __name__ == "__main__":
    unittest.main()
