"""Benchmark: Async CUDA launch timing vs synchronized CUDA Event timing (CPU fallback supported).

Respects `LAB_TARGET` (defaults to `solution`, or set `LAB_TARGET=exercise` to verify your Kata).
"""

from __future__ import annotations

import importlib
import os
import time
import torch


def main() -> None:
    target = os.environ.get("LAB_TARGET", "solution")
    mod = importlib.import_module(target)
    print(f"[Target module] {target}.py")
    print(f"[Zero-copy check] {mod.inspect_zero_copy_transpose(8, 16)}")
    flops_info = mod.transformer_layer_forward_flops(batch=1, seq_len=4096, hidden_dim=4096)
    print(f"[Transformer 1-layer FLOPs (B=1,S=4096,d=4096)] {flops_info['total_flops'] / 1e12:.3f} TFLOPs\n")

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
        torch.cuda.synchronize()
        start = torch.cuda.Event(enable_timing=True)
        end = torch.cuda.Event(enable_timing=True)
        start.record()
        _ = a @ b
        end.record()
        torch.cuda.synchronize()
        real_ms = start.elapsed_time(end)
        tflops = (2.0 * n * n * n) / (real_ms * 1e-3) / 1e12
        print(
            f"[GPU {torch.cuda.get_device_name(0)}] naive perf_counter={naive_ms:.4f} ms "
            f"vs real CUDA Event={real_ms:.4f} ms ({tflops:.2f} TFLOPS)"
        )
    else:
        print(
            f"[CPU fallback] matmul {n}x{n} elapsed={naive_ms:.3f} ms "
            "(run on NVIDIA GPU to observe async CUDA launch bias)"
        )


if __name__ == "__main__":
    main()
