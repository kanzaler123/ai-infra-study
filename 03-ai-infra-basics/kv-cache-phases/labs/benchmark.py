"""Benchmark: O(N^2) no-cache recompute vs O(N) KV-cached incremental decoding (CPU or CUDA)."""

from __future__ import annotations

import importlib
import os
import sys
import time
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "solution")
mod = importlib.import_module(TARGET)
decode_attention_step_reference = mod.decode_attention_step_reference
decode_attention_with_kv_cache = mod.decode_attention_with_kv_cache


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    d = 64
    print(f"Target: {TARGET} | Device: {device} | head_dim={d}")
    for seq_len in (64, 128, 256):
        q = torch.randn(seq_len, d, device=device)
        k = torch.randn(seq_len, d, device=device)
        v = torch.randn(seq_len, d, device=device)

        t0 = time.perf_counter()
        for t in range(1, seq_len + 1):
            _ = decode_attention_step_reference(q[:t], k[:t], v[:t])[-1:]
        if device == "cuda":
            torch.cuda.synchronize()
        no_cache_ms = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        _, nbytes = decode_attention_with_kv_cache(q, k, v)
        if device == "cuda":
            torch.cuda.synchronize()
        cached_ms = (time.perf_counter() - t1) * 1000

        print(
            f"S={seq_len:>3} | no_cache={no_cache_ms:>7.2f} ms | kv_cache={cached_ms:>6.2f} ms | "
            f"speedup={no_cache_ms / max(cached_ms, 1e-6):>5.2f}x | kv_nbytes={nbytes}"
        )


if __name__ == "__main__":
    main()
