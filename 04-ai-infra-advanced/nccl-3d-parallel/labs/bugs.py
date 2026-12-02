"""Stage 4 Fault-Injection Drills: Row-Before-Column Nonlinearity Bug & PCIe/IB Ring Latency Trap."""

from __future__ import annotations

import sys
from pathlib import Path
import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import megatron_tp_mlp_forward, ring_allreduce_time_s


def drill_1_row_parallel_before_gelu_breaks_equivalence() -> None:
    """Fault 1: Applying GeLU to unreduced RowParallel partial sums breaks math because GeLU(a+b) != GeLU(a)+GeLU(b)."""
    print("=== Drill 1: 反序切分（先行切再过 GeLU 不做 AllReduce）彻底破坏数学等价性 ===")
    torch.manual_seed(0)
    x = torch.randn(4, 32)
    w1 = torch.randn(32, 64)
    w2 = torch.randn(64, 32)

    ref = F.gelu(x @ w1) @ w2
    good, _ = megatron_tp_mlp_forward(x, w1, w2, tp_size=2)

    # Buggy: split input dim of w1 (RowParallel first!) and skip AllReduce before GeLU
    x0, x1 = x.chunk(2, dim=1)
    w1_0, w1_1 = w1.chunk(2, dim=0)
    bad_mid = F.gelu(x0 @ w1_0) + F.gelu(x1 @ w1_1)  # BUG: GeLU(a) + GeLU(b) != GeLU(a + b)!
    bad = bad_mid @ w2

    good_err = (good - ref).abs().max().item()
    bad_err = (bad - ref).abs().max().item()
    print(f"  [Megatron 列切->GeLU->行切] max_err = {good_err:.2e} (严格等价，仅 1 次 AllReduce)")
    print(f"  [错误反序 行切->GeLU 无同步] max_err = {bad_err:.2f} (非线性函数不可分配，输出完全错误!)")
    assert good_err < 1e-4
    assert bad_err > 5.0
    print("  [根治] 永远先 ColumnParallel 过逐元素非线性（零通信），再 RowParallel 接 1 次 AllReduce。\n")


def drill_2_small_tensor_ring_latency_explosion_and_pcie_tp_cliff() -> None:
    """Fault 2: Running TP AllReduce over PCIe (25 GB/s) vs NVLink (450 GB/s), or Ring on huge N with tiny payload."""
    print("=== Drill 2: 跨 PCIe 跑重 TP 通信悬崖 + 大规模集群小张量 Ring 跳数延迟爆炸 ===")
    # 1) 16 MB TP activation AllReduce across 8 GPUs: NVLink 450 GB/s vs PCIe4 25 GB/s
    bytes_16m = 16 * 1024 * 1024
    t_nvlink_ms = ring_allreduce_time_s(bytes_16m, 8, latency_s=1e-6, link_bw_bytes_s=450e9) * 1e3
    t_pcie_ms = ring_allreduce_time_s(bytes_16m, 8, latency_s=2e-6, link_bw_bytes_s=25e9) * 1e3

    # 2) Tiny 4 KB scalar sync on N=1024 Ring: 2*(N-1)*alpha dominates completely!
    t_tiny_ring_ms = ring_allreduce_time_s(4096, 1024, latency_s=3e-6, link_bw_bytes_s=50e9) * 1e3

    print(f"  [TP=8 16MB] NVLink={t_nvlink_ms:.3f} ms vs PCIe={t_pcie_ms:.3f} ms (慢了 {t_pcie_ms/t_nvlink_ms:.1f}x!)")
    print(f"  [N=1024 4KB Ring] 跳数延迟项占主导 -> 耗时高达 {t_tiny_ring_ms:.2f} ms (带宽几乎闲置!)")
    assert t_pcie_ms > 15.0 * t_nvlink_ms
    assert t_tiny_ring_ms > 5.0
    print("  [根治] TP 锁死在单机 NVLink 域内；大集群小张量依靠 NCCL Tree AllReduce (O(log N) 跳数) + 梯度分桶。\n")


if __name__ == "__main__":
    drill_1_row_parallel_before_gelu_breaks_equivalence()
    drill_2_small_tensor_ring_latency_explosion_and_pcie_tp_cliff()
    print("All NCCL & 3D Parallelism fault drills completed cleanly.")
