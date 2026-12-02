"""Stage 0A · cpu-gpu-mental 红灯驱动 Kata 练习模板。

运行测试（初始应全部红灯 [TODO]）：
    python scripts/run-labs.py --node cpu-gpu-mental
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, TypeVar

T = TypeVar("T")
R = TypeVar("R")


def recommend_device(
    flops: float,
    transfer_bytes: int,
    cpu_gflops: float,
    gpu_gflops: float,
    pcie_gbps: float,
    kernel_launch_us: float = 20.0,
) -> dict[str, Any]:
    """估算 CPU vs GPU（含 PCIe 搬运与 Kernel Launch 开销）的执行耗时并给出分流建议。

    公式：
        cpu_ms = (flops / (cpu_gflops * 1e9)) * 1000.0
        gpu_ms = (kernel_launch_us / 1000.0)
               + (transfer_bytes / (pcie_gbps * 1e9)) * 1000.0
               + (flops / (gpu_gflops * 1e9)) * 1000.0
        speedup = cpu_ms / gpu_ms (若 gpu_ms == 0 则为 1.0)
        recommended = "gpu" if gpu_ms < cpu_ms else "cpu"

    参数校验：
        `flops >= 0`, `transfer_bytes >= 0`, `kernel_launch_us >= 0`,
        `cpu_gflops > 0`, `gpu_gflops > 0`, `pcie_gbps > 0`；任一不满足抛出 ValueError。

    返回字典：
        `{"cpu_ms": float, "gpu_ms": float, "speedup": float, "recommended": str}`。
    """
    # TODO(Kata): 校验参数并计算 CPU/GPU 耗时、加速比与推荐设备
    raise NotImplementedError("TODO(Kata): implement recommend_device")


class ThreadSafeCounter:
    """使用 threading.Lock 保护的线程安全计数器。

    要求：
    - `__init__(self, initial: int = 0)`: 初始化内部计数值与互斥锁。
    - `increment(self, delta: int = 1) -> int`: 在锁保护下原子增加 `delta` 并返回更新后的值。
    - `value` (property): 在锁保护下返回当前整数计数值。
    """

    def __init__(self, initial: int = 0) -> None:
        # TODO(Kata): 初始化计数值与 threading.Lock
        raise NotImplementedError("TODO(Kata): implement ThreadSafeCounter.__init__")

    def increment(self, delta: int = 1) -> int:
        # TODO(Kata): 在互斥锁临界区内递增并返回新值
        raise NotImplementedError("TODO(Kata): implement ThreadSafeCounter.increment")

    @property
    def value(self) -> int:
        # TODO(Kata): 在互斥锁保护下读取当前值
        raise NotImplementedError("TODO(Kata): implement ThreadSafeCounter.value")


def parallel_map_io(
    fn: Callable[[T], R],
    items: Iterable[T],
    max_workers: int = 4,
) -> list[R]:
    """使用 ThreadPoolExecutor 并发执行 IO 密集型函数，并严格保持输入顺序返回结果列表。

    若 `max_workers < 1`，抛出 ValueError。
    """
    # TODO(Kata): 使用 concurrent.futures.ThreadPoolExecutor 保序并发执行
    raise NotImplementedError("TODO(Kata): implement parallel_map_io")


def run_isolated_python(code: str, timeout_s: float = 5.0) -> dict[str, Any]:
    """在独立子进程中执行一段 Python 代码并实施严格超时隔离。

    参数校验：若 `timeout_s <= 0`，抛出 ValueError。

    返回字典必须包含 4 个键：
    - `"returncode"`: int（正常退出为子进程退出码；超时强杀返回 `-1`）
    - `"stdout"`: str
    - `"stderr"`: str
    - `"timed_out"`: bool（是否触发超时强杀）

    注意：超时或子进程报错退出均不得抛出异常，而是如实写入返回字典。
    """
    # TODO(Kata): 调用 subprocess.run([sys.executable, "-c", code], ...) 并妥善处理 TimeoutExpired
    raise NotImplementedError("TODO(Kata): implement run_isolated_python")
