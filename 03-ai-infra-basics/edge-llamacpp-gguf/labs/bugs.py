"""Stage 3 Fault-Injection Drills: mmap Page-Cache Thrashing & Naive PCIe MoE Weight Streaming."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import estimate_gguf_mmap_footprint, plan_moe_hybrid_offload


def drill_1_mmap_ram_overflow_causes_ssd_thrashing_collapse() -> None:
    """Fault 1: Exceeding physical RAM under mmap triggers full-file SSD thrashing every token."""
    print("=== Drill 1: mmap 超出物理内存触发 LRU 顺序扫盘抖动 (SSD Thrashing) ===")
    ram_gb = 32.0
    ddr5_bw = 100.0  # GB/s
    nvme_bw = 3.5    # GB/s effective random/mixed page-fault throughput

    # Case A: 70B Q4_K_M (~42 GiB total) on 32 GB RAM with 0 GPU offload -> spills out of Page Cache
    bad = estimate_gguf_mmap_footprint(
        num_params_b=70.0, bpw=4.85, n_layers=80, n_kv_heads=8, head_dim=128,
        ctx_len=4096, kv_bytes=2.0, ram_gb=ram_gb, vram_gb=24.0, gpu_layers=0,
    )
    # Under cyclic LRU scan when working_set > RAM, nearly 100% of layers miss Page Cache per token!
    t_bad_ms = (bad["cpu_ram_gib"] / nvme_bw) * 1000.0

    # Case B: Offload 36/80 layers to 24 GB GPU -> CPU working set drops to ~22.6 GiB (< 85% of 32 GB)
    good = estimate_gguf_mmap_footprint(
        num_params_b=70.0, bpw=4.85, n_layers=80, n_kv_heads=8, head_dim=128,
        ctx_len=4096, kv_bytes=2.0, ram_gb=ram_gb, vram_gb=24.0, gpu_layers=36,
    )
    t_good_ms = (good["gpu_vram_gib"] / 900.0 + good["cpu_ram_gib"] / ddr5_bw) * 1000.0

    print(f"  [抖动事故] CPU 工作集={bad['cpu_ram_gib']:.1f} GiB > 85% RAM ({ram_gb*0.85:.1f} GiB), thrashing_risk={bad['thrashing_risk']}")
    print(f"            每步触发全盘缺页读 -> {t_bad_ms:.0f} ms/tok ({1000/t_bad_ms:.2f} tok/s)")
    print(f"  [正常卸载] GPU={good['gpu_vram_gib']:.1f} GiB + CPU={good['cpu_ram_gib']:.1f} GiB, thrashing_risk={good['thrashing_risk']}")
    print(f"            全量驻留 Page Cache -> {t_good_ms:.1f} ms/tok ({1000/t_good_ms:.2f} tok/s, 快 {t_bad_ms/t_good_ms:.1f}x!)")
    assert bad["thrashing_risk"] and not good["thrashing_risk"]
    assert t_bad_ms > t_good_ms * 30.0
    print("  [根治] 保证常驻 CPU 权重+KV 留出 15%+ OS 余量，或降低量化档位/切分 GPU 层，必要时启用 --mlock。\n")


def drill_2_naive_pcie_weight_streaming_vs_ktransformers_cpu_compute() -> None:
    """Fault 2: Streaming cold MoE experts over PCIe stalls decode at ~2 tok/s vs in-place CPU compute."""
    print("=== Drill 2: MoE 朴素经 PCIe 搬运冷专家 vs CPU 就地计算（仅传 KB 激活） ===")
    layers = [
        {"name": f"layer_{i}", "dense_gb": 0.25, "routed_experts_gb": 6.0, "is_moe": True}
        for i in range(60)
    ]
    plan = plan_moe_hybrid_offload(
        layers,
        vram_budget_gb=22.0,
        gpu_bw_gbs=1000.0,
        cpu_bw_gbs=180.0,
        pcie_bw_gbs=24.0,
        active_expert_ratio=8.0 / 256.0,
        activation_mb_per_layer=0.064,
    )
    print(f"  [朴素经 PCIe 搬专家权重] {plan['naive_pcie_stream_ms']:.1f} ms/tok ({1000/plan['naive_pcie_stream_ms']:.2f} tok/s) -> 彻底撞死 PCIe 24 GB/s 墙!")
    print(f"  [异构卸载 CPU 就地计算 ] {plan['hybrid_compute_ms']:.1f} ms/tok ({1000/plan['hybrid_compute_ms']:.2f} tok/s) -> 提速 {plan['speedup_vs_naive']:.2f}x!")
    assert plan["speedup_vs_naive"] > 5.0
    print("  [根治] 把每步必用的 Attention/MLA/Shared Expert 锁死在 GPU，冷路由专家原地留在 CPU DDR5 并用 AMX/AVX-512 计算。\n")


if __name__ == "__main__":
    drill_1_mmap_ram_overflow_causes_ssd_thrashing_collapse()
    drill_2_naive_pcie_weight_streaming_vs_ktransformers_cpu_compute()
    print("All Edge llama.cpp & GGUF fault drills completed cleanly.")
