"""Stage 0A · cpu-gpu-mental 真实生产故障演练（Fault-Injection Drill）。

运行方式：
    python scripts/run-labs.py --node cpu-gpu-mental --mode bugs
"""

from __future__ import annotations

import threading
import time

from solution import recommend_device


def demo_bug_1_thread_race_condition() -> None:
    print("=" * 68)
    print("[Bug 1] 多线程非原子读-改-写竞态条件（Lost Updates）")
    print("=" * 68)

    num_threads = 8
    increments_per_thread = 100
    expected = num_threads * increments_per_thread

    # 错误写法：读取后发生调度切换再写回，大量更新凭空丢失
    unsafe = {"count": 0}

    def bad_worker() -> None:
        for _ in range(increments_per_thread):
            cur = unsafe["count"]
            time.sleep(0)  # 主动让出 GIL，复现真实线程交错窗口
            unsafe["count"] = cur + 1

    # 修复写法：使用 threading.Lock 保护整个读-改-写临界区
    safe = {"count": 0}
    lock = threading.Lock()

    def good_worker() -> None:
        for _ in range(increments_per_thread):
            with lock:
                cur = safe["count"]
                time.sleep(0)
                safe["count"] = cur + 1

    t_bad = [threading.Thread(target=bad_worker) for _ in range(num_threads)]
    for t in t_bad:
        t.start()
    for t in t_bad:
        t.join()

    t_good = [threading.Thread(target=good_worker) for _ in range(num_threads)]
    for t in t_good:
        t.start()
    for t in t_good:
        t.join()

    print(f"  预期总计数 = {expected} ({num_threads} 线程 × {increments_per_thread} 次)")
    print(f"  [错误前] 无锁并发结果 = {unsafe['count']} (丢失了 {expected - unsafe['count']} 次更新!)")
    print(f"  [修复后] 加锁并发结果 = {safe['count']} (零丢失，100% 精确!)\n")


def demo_bug_2_small_tensor_gpu_slowdown() -> None:
    print("=" * 68)
    print("[Bug 2] 小矩阵盲目搬上 GPU 反而变慢（PCIe + Kernel Launch 淹没算力）")
    print("=" * 68)
    print(f"  {'矩阵 N×N':<10} | {'CPU (ms)':>10} | {'GPU总耗时(ms)':>13} | {'GPU加速比':>9} | 建议")
    print("  " + "-" * 60)
    for n in [16, 64, 128, 256, 512, 1024, 2048]:
        r = recommend_device(
            flops=2.0 * (n**3),
            transfer_bytes=3 * 4 * (n**2),
            cpu_gflops=100.0,
            gpu_gflops=20_000.0,
            pcie_gbps=25.0,
            kernel_launch_us=20.0,
        )
        verdict = "留在 CPU (上GPU反慢!)" if r["recommended"] == "cpu" else "卸载 GPU (显著提速)"
        print(
            f"  N={n:<8d} | {r['cpu_ms']:10.5f} | {r['gpu_ms']:13.5f} | {r['speedup']:8.2f}x | {verdict}"
        )


if __name__ == "__main__":
    demo_bug_1_thread_race_condition()
    demo_bug_2_small_tensor_gpu_slowdown()
