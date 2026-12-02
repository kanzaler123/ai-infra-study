"""Benchmark: Compare tile buffer footprint and numerical error across sequence lengths."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "solution")
mod = importlib.import_module(TARGET)
flash_attention_tiled_forward = mod.flash_attention_tiled_forward
standard_attention = mod.standard_attention


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    d = 64
    print(f"Target: {TARGET} | Device: {device} | head_dim={d} | block_m=32, block_n=32")
    for n in (128, 256, 512):
        q = torch.randn(n, d, device=device)
        k = torch.randn(n, d, device=device)
        v = torch.randn(n, d, device=device)
        ref = standard_attention(q, k, v, causal=True)
        out, _, max_tile = flash_attention_tiled_forward(q, k, v, block_m=32, block_n=32, causal=True)
        err = (ref - out).abs().max().item()
        print(f"N={n:>4} | naive S matrix={n*n:>7} elems | tiled scratchpad={max_tile:>4} elems ({(n*n)/max_tile:>5.1f}x smaller) | max_err={err:.2e}")


if __name__ == "__main__":
    main()
