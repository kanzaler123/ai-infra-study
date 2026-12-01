"""Benchmark: Compare tile buffer footprint and numerical error across sequence lengths."""

from __future__ import annotations

import torch
from starter import flash_attention_tiled_forward, standard_attention


def main() -> None:
    device = "cuda" if torch.cuda.is_available() else "cpu"
    d = 64
    print(f"Device: {device} | head_dim={d} | block_m=32, block_n=32")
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
