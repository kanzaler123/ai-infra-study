"""Stage 0A · cpu-gpu-mental 自动化单元测试。"""

from __future__ import annotations

import importlib
import os
import threading
import time
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestCpuGpuMental(unittest.TestCase):
    def test_recommend_device_small_vs_large_matmul(self) -> None:
        # 小矩阵 32x32 FP32：计算量小，PCIe + 20us 启动税使 CPU 更快
        n_small = 32
        small = mod.recommend_device(
            flops=2.0 * (n_small**3),
            transfer_bytes=3 * 4 * (n_small**2),
            cpu_gflops=100.0,
            gpu_gflops=20_000.0,
            pcie_gbps=25.0,
            kernel_launch_us=20.0,
        )
        self.assertEqual(small["recommended"], "cpu")
        self.assertLess(small["cpu_ms"], small["gpu_ms"])
        self.assertLess(small["speedup"], 1.0)

        # 大矩阵 2048x2048 FP32：立方级算力远超平方级搬运，GPU 碾压
        n_large = 2048
        large = mod.recommend_device(
            flops=2.0 * (n_large**3),
            transfer_bytes=3 * 4 * (n_large**2),
            cpu_gflops=100.0,
            gpu_gflops=20_000.0,
            pcie_gbps=25.0,
            kernel_launch_us=20.0,
        )
        self.assertEqual(large["recommended"], "gpu")
        self.assertGreater(large["speedup"], 20.0)

    def test_thread_safe_counter_zero_lost_updates(self) -> None:
        counter = mod.ThreadSafeCounter(initial=10)
        num_threads = 8
        iters_per_thread = 1500

        def worker() -> None:
            for _ in range(iters_per_thread):
                counter.increment(1)

        threads = [threading.Thread(target=worker) for _ in range(num_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        self.assertEqual(counter.value, 10 + num_threads * iters_per_thread)

    def test_parallel_map_io_preserves_order_and_speeds_up(self) -> None:
        delays = [0.08, 0.01, 0.05, 0.02]

        def io_task(idx_and_delay: tuple[int, float]) -> str:
            idx, d = idx_and_delay
            time.sleep(d)
            return f"item-{idx}"

        t0 = time.perf_counter()
        res = mod.parallel_map_io(io_task, list(enumerate(delays)), max_workers=4)
        elapsed = time.perf_counter() - t0

        self.assertEqual(res, ["item-0", "item-1", "item-2", "item-3"])
        # 串行总和 0.16s，4 并发应在 ~0.08s 左右完成（留充足余量给 CI 抖动）
        self.assertLess(elapsed, 0.145)

    def test_run_isolated_python_normal_crash_and_timeout(self) -> None:
        ok = mod.run_isolated_python("print('ok-42')", timeout_s=5.0)
        self.assertEqual(ok["returncode"], 0)
        self.assertEqual(ok["stdout"].strip(), "ok-42")
        self.assertFalse(ok["timed_out"])

        crash = mod.run_isolated_python("import sys; sys.stderr.write('boom'); sys.exit(7)", timeout_s=5.0)
        self.assertEqual(crash["returncode"], 7)
        self.assertIn("boom", crash["stderr"])
        self.assertFalse(crash["timed_out"])

        hung = mod.run_isolated_python("import time; time.sleep(10)", timeout_s=0.15)
        self.assertTrue(hung["timed_out"])
        self.assertEqual(hung["returncode"], -1)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            mod.recommend_device(-1.0, 0, 100.0, 1000.0, 25.0)
        with self.assertRaises(ValueError):
            mod.recommend_device(100.0, 0, 0.0, 1000.0, 25.0)
        with self.assertRaises(ValueError):
            mod.parallel_map_io(lambda x: x, [1, 2], max_workers=0)
        with self.assertRaises(ValueError):
            mod.run_isolated_python("print(1)", timeout_s=0.0)


if __name__ == "__main__":
    unittest.main()
