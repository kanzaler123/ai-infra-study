"""Fault-Injection Drill for `pytorch-internals`.

Demonstrates two classic PyTorch/CUDA traps:
  1. Un-synchronized CUDA timing (`time.perf_counter()` measures CPU kernel enqueue, not GPU execution).
     Runs on real NVIDIA GPU when available, or deterministic async-stream simulation on CPU.
  2. Non-contiguous `.transpose().view(-1)` RuntimeError + `expand()` zero-stride in-place aliasing bug.

Run directly:
    python scripts/run-labs.py --node pytorch-internals --mode bugs
"""

from __future__ import annotations

import threading
import time
import torch


def drill_unsynchronized_cuda_timing() -> None:
    print("=== [Bug 1] Un-synchronized CUDA timing (`perf_counter` vs `cuda.Event + synchronize`) ===")
    if torch.cuda.is_available():
        n = 2048
        a = torch.randn(n, n, device="cuda", dtype=torch.float16)
        b = torch.randn(n, n, device="cuda", dtype=torch.float16)
        # Warmup GPU clock & cuBLAS handles
        for _ in range(3):
            _ = a @ b
        torch.cuda.synchronize()

        # BUG: measuring async CUDA stream enqueue without synchronize()
        t0 = time.perf_counter()
        for _ in range(5):
            _ = a @ b
        naive_ms = (time.perf_counter() - t0) * 1000 / 5
        torch.cuda.synchronize()

        # FIX: record hardware events in CUDA stream + synchronize()
        s = torch.cuda.Event(enable_timing=True)
        e = torch.cuda.Event(enable_timing=True)
        s.record()
        for _ in range(5):
            _ = a @ b
        e.record()
        torch.cuda.synchronize()
        real_ms = s.elapsed_time(e) / 5
        tflops = (2.0 * n * n * n) / (real_ms * 1e-3) / 1e12
        print(f"  GPU: {torch.cuda.get_device_name(0)}")
        print(f"  BUGGY naive perf_counter : {naive_ms:8.4f} ms/iter  <- CPU enqueue only (fake speedup!)")
        print(f"  FIXED CUDA Event + sync  : {real_ms:8.4f} ms/iter  | {tflops:.2f} TFLOPS\n")
        assert real_ms > 0.0
    else:
        # CPU-only fallback: simulate async GPU worker thread to illustrate exact enqueue vs execution gap
        done = threading.Event()

        def fake_gpu_kernel():
            time.sleep(0.03)
            done.set()

        t0 = time.perf_counter()
        worker = threading.Thread(target=fake_gpu_kernel)
        worker.start()
        naive_ms = (time.perf_counter() - t0) * 1000  # CPU enqueue only!
        done.wait()
        worker.join()
        real_ms = (time.perf_counter() - t0) * 1000
        print(f"  [CPU Async-Stream Simulation] BUGGY enqueue={naive_ms:.3f} ms vs FIXED sync={real_ms:.3f} ms\n")
        assert real_ms > naive_ms * 5


def drill_noncontiguous_view_and_zero_stride_aliasing() -> None:
    print("=== [Bug 2] Non-contiguous `.transpose().view(-1)` crash & `expand()` zero-stride aliasing ===")
    x = torch.arange(12, dtype=torch.float32).reshape(3, 4)
    x_t = x.transpose(0, 1)  # stride=(1, 4), non-contiguous

    caught_runtime_error = False
    try:
        _ = x_t.view(-1)  # BUG: assumes transposed view is contiguous!
    except RuntimeError as exc:
        caught_runtime_error = True
        print(f"  BUGGY x.transpose(0,1).view(-1) raised RuntimeError: {str(exc).splitlines()[0]}")
    assert caught_runtime_error

    fixed_flat = x_t.contiguous().view(-1)
    print(f"  FIXED x.transpose(0,1).contiguous().view(-1): shape={tuple(fixed_flat.shape)}, new_ptr={fixed_flat.data_ptr() != x.data_ptr()}")

    # Bonus trap: expand() sets stride=0 -> multiple logical rows share ONE physical memory slot!
    row = torch.tensor([[1.0, 2.0, 3.0, 4.0]])
    expanded = row.expand(3, 4)
    print(f"  TRAP  row.expand(3,4) stride={expanded.stride()} (stride[0]=0 -> zero extra bytes)")
    expanded[0, 0] = 999.0  # silently corrupts row 1 and row 2!
    print(f"  After expanded[0,0]=999 -> expanded[:,0] = {expanded[:, 0].tolist()} (ALL rows mutated!)")
    assert expanded[:, 0].tolist() == [999.0, 999.0, 999.0]

    safe_expanded = row.expand(3, 4).clone()
    safe_expanded[0, 0] = -1.0
    print(f"  FIXED row.expand(3,4).clone()[:,0]       = {safe_expanded[:, 0].tolist()} (isolated copy!)")
    assert safe_expanded[:, 0].tolist() == [-1.0, 999.0, 999.0]


if __name__ == "__main__":
    drill_unsynchronized_cuda_timing()
    drill_noncontiguous_view_and_zero_stride_aliasing()
    print("\nAll pytorch-internals fault-injection drills observed and verified.")
