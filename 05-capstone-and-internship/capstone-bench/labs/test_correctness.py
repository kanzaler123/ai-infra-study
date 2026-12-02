import importlib
import os
import random
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
BenchSample = TARGET.BenchSample
percentile = TARGET.percentile
bootstrap_median_ci = TARGET.bootstrap_median_ci
summarize_variant = TARGET.summarize_variant
compare_ablation = TARGET.compare_ablation
render_ablation_markdown = TARGET.render_ablation_markdown


class TestCapstoneBenchEngine(unittest.TestCase):
    def test_percentile_linear_interpolation_and_validation(self):
        vals = [40.0, 10.0, 30.0, 20.0]
        self.assertAlmostEqual(percentile(vals, 0.0), 10.0)
        self.assertAlmostEqual(percentile(vals, 0.5), 25.0)
        self.assertAlmostEqual(percentile(vals, 0.25), 17.5)
        self.assertAlmostEqual(percentile(vals, 1.0), 40.0)
        with self.assertRaises(ValueError):
            percentile([], 0.5)
        with self.assertRaises(ValueError):
            percentile(vals, 1.5)

    def test_warmup_trimming_removes_cold_start_outliers(self):
        # First 5 samples (10% of 50) are huge cold-start CUDA Graph compile spikes!
        cold = [BenchSample(latency_ms=5000.0, ttft_ms=4500.0, peak_mem_mb=12000.0, passed=True) for _ in range(5)]
        steady = [BenchSample(latency_ms=100.0 + (i % 5), ttft_ms=30.0, peak_mem_mb=8200.0, passed=True) for i in range(45)]
        s_trimmed = summarize_variant("steady", cold + steady, warmup_ratio=0.1)
        s_raw = summarize_variant("raw", cold + steady, warmup_ratio=0.0)

        self.assertEqual(s_trimmed.valid_n, 45)
        self.assertLess(s_trimmed.p99_ms, 110.0)
        self.assertGreater(s_raw.p99_ms, 4000.0)
        self.assertEqual(s_trimmed.peak_mem_mb, 8200.0)

    def test_bootstrap_ci_is_deterministic_and_brackets_median(self):
        rng = random.Random(123)
        data = [rng.gauss(200.0, 15.0) for _ in range(80)]
        ci1 = bootstrap_median_ci(data, n_boot=300, seed=7)
        ci2 = bootstrap_median_ci(data, n_boot=300, seed=7)
        self.assertEqual(ci1, ci2)
        med = percentile(data, 0.5)
        self.assertLessEqual(ci1[0], med)
        self.assertGreaterEqual(ci1[1], med)

    def test_ablation_ships_significant_speedup_and_blocks_quality_regression(self):
        rng = random.Random(9)
        base_samples = [BenchSample(rng.gauss(400.0, 15.0), 120.0, 10000.0, True) for _ in range(60)]
        fast_ok = [BenchSample(rng.gauss(180.0, 10.0), 40.0, 10500.0, True) for _ in range(60)]
        fast_broken = [
            BenchSample(rng.gauss(150.0, 10.0), 35.0, 9500.0, (i % 5 != 0))  # 80% pass rate!
            for i in range(60)
        ]

        b = summarize_variant("B0", base_samples)
        o1 = summarize_variant("O1_prefix_xgrammar", fast_ok)
        bad = summarize_variant("O2_over_quantized", fast_broken)

        rep_ok = compare_ablation(b, o1)
        self.assertEqual(rep_ok.verdict, "SHIP_IMPROVED")
        self.assertTrue(rep_ok.significant_improvement)
        self.assertFalse(rep_ok.quality_regressed)
        self.assertGreater(rep_ok.speedup_p50, 2.0)
        self.assertAlmostEqual(rep_ok.mem_delta_mb, 500.0, places=3)

        rep_bad = compare_ablation(b, bad)
        self.assertEqual(rep_bad.verdict, "BLOCK_QUALITY_REGRESSION")
        self.assertTrue(rep_bad.quality_regressed)

    def test_markdown_report_contains_required_columns_and_verdicts(self):
        base = summarize_variant("B0", [BenchSample(300.0, 100.0, 8000.0, True) for _ in range(20)])
        cand = summarize_variant("O1", [BenchSample(150.0, 40.0, 8400.0, True) for _ in range(20)])
        md = render_ablation_markdown(base, [cand])
        self.assertIn("| Variant | N | P50 (95% CI) | P95 | P99 | Speedup | Mem Delta (MB) | Pass Rate | Verdict |", md)
        self.assertIn("`B0`", md)
        self.assertIn("`O1`", md)
        self.assertIn("2.00x", md)
        self.assertIn("+400.0", md)
        self.assertIn("`SHIP_IMPROVED`", md)


if __name__ == "__main__":
    unittest.main()
