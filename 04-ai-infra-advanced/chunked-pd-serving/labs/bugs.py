"""Stage 4 Fault-Injection Drills: Generation Stall & Over-Chunked KV Re-read Explosion."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import ServingHardware, simulate_interference


def drill_1_colocated_generation_stall_vs_chunked_and_pd() -> None:
    """Fault 1: Monolithic 16K prefill stalls online decode users by >10x on P99 TPOT."""
    print("=== Drill 1: 传统混部 16K 长 Prompt 注入触发严重 Generation Stall ===")
    hw = ServingHardware()
    colo = simulate_interference(hw, mode="colocated", prompt_len=16384, n_dec=8, decode_steps=60)
    chunk = simulate_interference(hw, mode="chunked", prompt_len=16384, n_dec=8, decode_steps=60, chunk_size=1024)
    pd = simulate_interference(hw, mode="pd_disagg", prompt_len=16384, n_dec=8, decode_steps=60, layerwise_stream=True)

    for rep in (colo, chunk, pd):
        print(f"  [{rep['mode']:9s}] TTFT={rep['ttft_ms']:7.1f} ms | TPOT P50={rep['tpot_p50_ms']:5.1f} ms | P99={rep['tpot_p99_ms']:7.1f} ms | KV_reread={rep['kv_reread_factor']:.1f}x")
    assert colo["tpot_p99_ms"] > 5.0 * chunk["tpot_p99_ms"]
    assert pd["tpot_p99_ms"] < chunk["tpot_p99_ms"]
    print("  [根治] 单机开启 Chunked Prefill 压平 P99 TPOT；大规模严 SLO 集群采用 PD 分离 + 逐层 RDMA 流水。\n")


def drill_2_over_chunking_quadratic_kv_reread_degrades_ttft() -> None:
    """Fault 2: Setting chunk_size=64 (too tiny, < T*) causes quadratic KV cache re-reads and ruins TTFT."""
    print("=== Drill 2: Chunk 切得过碎 (C=64 < T*) 引发二次 KV 重复读反噬 TTFT ===")
    hw = ServingHardware()
    sweet = simulate_interference(hw, mode="chunked", prompt_len=16384, n_dec=8, decode_steps=300, chunk_size=1024)
    tiny = simulate_interference(hw, mode="chunked", prompt_len=16384, n_dec=8, decode_steps=300, chunk_size=64)

    print(f"  [甜点 Chunk=1024] TTFT={sweet['ttft_ms']:7.1f} ms | KV 重复读={sweet['kv_reread_factor']:5.1f}x")
    print(f"  [过碎 Chunk=64  ] TTFT={tiny['ttft_ms']:7.1f} ms | KV 重复读={tiny['kv_reread_factor']:5.1f}x (TTFT 恶化 {tiny['ttft_ms']/sweet['ttft_ms']:.2f}x!)")
    assert tiny["kv_reread_factor"] > 10.0 * sweet["kv_reread_factor"]
    assert tiny["ttft_ms"] > 2.0 * sweet["ttft_ms"]
    print("  [根治] Chunk 预算 C 必须高于硬件 Roofline 拐点 T*，工业界甜点通常落在 [512, 2048]。\n")


if __name__ == "__main__":
    drill_1_colocated_generation_stall_vs_chunked_and_pd()
    drill_2_over_chunking_quadratic_kv_reread_degrades_ttft()
    print("All Chunked Prefill & PD Disaggregation fault drills completed cleanly.")
