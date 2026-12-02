"""Benchmark: Sweep GEMM batch size M on GPU (or CPU fallback) to observe Roofline slope -> ceiling."""

from __future__ import annotations

import importlib
import os
import sys
import time
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "solution")
gemm_arithmetic_intensity = importlib.import_module(TARGET).gemm_arithmetic_intensity


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.bfloat16 if device == "cuda" else torch.float32
    elem_bytes = 2.0 if dtype == torch.bfloat16 else 4.0
    k = n = 2048 if device == "cuda" else 512
    w = torch.randn(k, n, device=device, dtype=dtype)

    print(f"Target: {TARGET} | Device: {device} | dtype: {dtype} | K=N={k}")
    print(f"{'M':>6} | {'AI (F/B)':>10} | {'Latency (ms)':>13} | {'Achieved GFLOPS':>15}")
    print("-" * 54)
    for m in (1, 4, 16, 64, 256, 1024):
        x = torch.randn(m, k, device=device, dtype=dtype)
        for _ in range(5):
            _ = x @ w
        if device == "cuda":
            torch.cuda.synchronize()
        iters = 20
        t0 = time.perf_counter()
        for _ in range(iters):
            _ = x @ w
        if device == "cuda":
            torch.cuda.synchronize()
        ms = (time.perf_counter() - t0) * 1000 / iters
        gflops = (2.0 * m * n * k) / (ms * 1e6)
        ai = gemm_arithmetic_intensity(m, n, k, elem_bytes=elem_bytes)
        print(f"{m:>6} | {ai:>10.2f} | {ms:>13.4f} | {gflops:>15.1f}")


if __name__ == "__main__":
    main()
