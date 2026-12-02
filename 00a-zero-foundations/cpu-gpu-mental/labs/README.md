# Lab · CPU vs GPU 与进程线程 Kata (`cpu-gpu-mental`)

- **硬件要求**：Tier 0（纯 CPU，Python 3.10+ 标准库，零外部依赖）
- **红灯/绿灯验证**：`python scripts/run-labs.py --node cpu-gpu-mental`
- **参考答案自检**：`python scripts/run-labs.py --node cpu-gpu-mental --mode solution --no-record`
- **故障演练观察**：`python scripts/run-labs.py --node cpu-gpu-mental --mode bugs`

## Kata 动手步骤

1. 先运行 `python scripts/run-labs.py --node cpu-gpu-mental`，确认初始状态为 **`[TODO]` 红灯**。
2. 打开 `exercise.py`，依次实现 4 个硬件建模与并发隔离原语：
   - `recommend_device(...)`：综合计算量、PCIe 搬运量与 Kernel Launch 固定税，算出 `cpu_ms`、`gpu_ms`、`speedup` 与推荐设备（`"cpu"` 或 `"gpu"`）。
   - `ThreadSafeCounter`：基于 `threading.Lock` 的线程安全计数器，经受 10 线程高并发压测零丢数。
   - `parallel_map_io(fn, items, max_workers)`：基于 `ThreadPoolExecutor` 并发执行 IO 任务并严格保留输入顺序。
   - `run_isolated_python(code, timeout_s)`：用 `subprocess.run` 在独立子进程安全执行 Python 代码片段，捕获标准输出/错误/退出码，且超时后返回 `timed_out=True` 而不向外抛异常。
3. 运行测试，确认 5/5 单元测试全绿！

## 分级提示（卡壳时再展开）

<details>
<summary>提示 1：recommend_device 的单位换算千万别差 1000 倍！</summary>

- `cpu_gflops` 单位是 $10^9$ FLOPs/s，所以 `cpu_ms = (flops / (cpu_gflops * 1e9)) * 1000.0`。
- `pcie_gbps` 单位是 $10^9$ Bytes/s，所以 `pcie_ms = (transfer_bytes / (pcie_gbps * 1e9)) * 1000.0`。
- `kernel_launch_us` 单位是微秒（µs），换算毫秒需要除以 `1000.0`！
- `gpu_ms = (kernel_launch_us / 1000.0) + pcie_ms + (flops / (gpu_gflops * 1e9)) * 1000.0`。

</details>

<details>
<summary>提示 2：parallel_map_io 如何既并发提速又严格保序？</summary>

- `concurrent.futures.ThreadPoolExecutor(max_workers=max_workers)` 内置的 `executor.map(fn, items)` 天然会**并发提交所有任务，并按原始输入顺序产出结果**！
- 只需在 `with ThreadPoolExecutor(max_workers=max_workers) as ex:` 内返回 `list(ex.map(fn, items))`（别忘了在进入前校验 `max_workers >= 1`）。

</details>

<details>
<summary>提示 3：run_isolated_python 超时时如何优雅拿到已捕获的输出？</summary>

- 使用 `subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout_s)`。
- 在 `except subprocess.TimeoutExpired as exc:` 分支里，`exc.stdout` 和 `exc.stderr` 可能是 `None`、`str` 或 `bytes`（Windows 与 Linux 存在细微差异），写个小转换辅助把它统一转成 `str`，并返回 `{"returncode": -1, "stdout": ..., "stderr": ..., "timed_out": True}`。

</details>

## 故障演练 (`bugs.py`) 说明

运行 `python scripts/run-labs.py --node cpu-gpu-mental --mode bugs` 可亲眼看到两类高频底层事故：
1. **Bug 1（多线程无锁竞态丢更新）**：8 个线程并发执行非原子读-改-写，目标累加 `800` 次却惨丢大半更新；加上 `threading.Lock` 后精确等于 `800`。
2. **Bug 2（小矩阵盲目搬上 GPU 反而慢数十倍）**：从 `N=16` 扫描到 `N=2048`，直观展示 PCIe 搬运与 `20 µs` Kernel 启动开销如何淹没小规模 GPU 算力，以及拐点出现在哪里。
