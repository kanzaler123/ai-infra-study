"""Stage 0A · cpu-gpu-mental 参考实现（纯 Python 标准库，零外部依赖）。"""

from __future__ import annotations

import concurrent.futures
import subprocess
import sys
import threading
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
    """估算 CPU vs GPU（含 PCIe 搬运与 Kernel Launch 开销）的执行耗时并给出分流建议。"""
    if flops < 0 or transfer_bytes < 0 or kernel_launch_us < 0:
        raise ValueError("flops, transfer_bytes, and kernel_launch_us must be >= 0")
    if cpu_gflops <= 0 or gpu_gflops <= 0 or pcie_gbps <= 0:
        raise ValueError("cpu_gflops, gpu_gflops, and pcie_gbps must be > 0")

    cpu_ms = (flops / (cpu_gflops * 1e9)) * 1000.0
    pcie_ms = (transfer_bytes / (pcie_gbps * 1e9)) * 1000.0
    gpu_compute_ms = (flops / (gpu_gflops * 1e9)) * 1000.0
    gpu_ms = (kernel_launch_us / 1000.0) + pcie_ms + gpu_compute_ms
    speedup = (cpu_ms / gpu_ms) if gpu_ms > 0.0 else 1.0
    recommended = "gpu" if gpu_ms < cpu_ms else "cpu"

    return {
        "cpu_ms": cpu_ms,
        "gpu_ms": gpu_ms,
        "speedup": speedup,
        "recommended": recommended,
    }


class ThreadSafeCounter:
    """使用 threading.Lock 保护的线程安全计数器。"""

    def __init__(self, initial: int = 0) -> None:
        self._lock = threading.Lock()
        self._value = int(initial)

    def increment(self, delta: int = 1) -> int:
        with self._lock:
            self._value += delta
            return self._value

    @property
    def value(self) -> int:
        with self._lock:
            return self._value


def parallel_map_io(
    fn: Callable[[T], R],
    items: Iterable[T],
    max_workers: int = 4,
) -> list[R]:
    """使用 ThreadPoolExecutor 并发执行 IO 密集型函数，并严格保持输入顺序返回结果列表。"""
    if isinstance(max_workers, bool) or not isinstance(max_workers, int) or max_workers < 1:
        raise ValueError(f"max_workers must be >= 1, got {max_workers!r}")
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        return list(executor.map(fn, items))


def _coerce_text(stream_val: str | bytes | None) -> str:
    if stream_val is None:
        return ""
    if isinstance(stream_val, bytes):
        return stream_val.decode("utf-8", errors="replace")
    return stream_val


def run_isolated_python(code: str, timeout_s: float = 5.0) -> dict[str, Any]:
    """在独立子进程中执行一段 Python 代码并实施严格超时隔离。"""
    if timeout_s <= 0:
        raise ValueError(f"timeout_s must be > 0, got {timeout_s!r}")

    try:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "timed_out": False,
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "returncode": -1,
            "stdout": _coerce_text(exc.stdout),
            "stderr": _coerce_text(exc.stderr),
            "timed_out": True,
        }
