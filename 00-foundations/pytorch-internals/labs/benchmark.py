"""Benchmark: Async CUDA launch timing vs synchronized CUDA Event timing (CPU fallback supported)."""

from __future__ import annotations

import time
import torch


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    n = 2048 if device == "cuda" else 512
    dtype = torch.float16 if device == "cuda" else torch.float32
    a = torch.randn(n, n, device=device, dtype=dtype)
    b = torch.randn(n, n, device=device, dtype=dtype)

    # Warmup
    for _ in range(5):
        _ = a @ b
    if device == "cuda":
        torch.cuda.synchronize()

    t0 = time.perf_counter()
    _ = a @ b
    naive_ms = (time.perf_counter() - t0) * 1000

    if device == "cuda":
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        _ = a @ b
        end.record()
        torch.cuda.synchronize()
        real_ms = start.elapsed_time(end)
        print(f"[GPU {torch.cuda.get_device_name(0)}] naive perf_counter={naive_ms:.4f} ms vs real CUDA Event={real_ms:.4f} ms")
    else:
        print(f"[CPU fallback] matmul {n}x{n} elapsed={naive_ms:.3f} ms (run on NVIDIA GPU to observe async CUDA launch bias)")


if __name__ == "__main__":
    main()
