"""Stage 4 Fault-Injection Drills: Causal Ring Load Imbalance & MoE Routing Collapse."""

from __future__ import annotations

import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import aux_free_router_balance, moe_decode_expert_batch_model, simulate_ring_attention_cp


def drill_1_contiguous_causal_cp_7x_straggler() -> None:
    """Fault 1: Contiguous splitting under causal mask gives Rank 3 ~7x the compute of Rank 0!"""
    print("=== Drill 1: 朴素顺序切分在 Causal Ring Attention 下导致 7x 极端负载失衡 ===")
    torch.manual_seed(0)
    q, k, v = [torch.randn(1, 2, 256, 32) for _ in range(3)]
    _, work_contig, skew_contig = simulate_ring_attention_cp(q, k, v, cp_size=4, zigzag=False)
    _, work_zigzag, skew_zigzag = simulate_ring_attention_cp(q, k, v, cp_size=4, zigzag=True)

    print(f"  [Contiguous 顺序切片] 各 Rank 计算对={work_contig} -> 负载偏斜比 = {skew_contig:.2f}x (Rank 0 闲置 85%!)")
    print(f"  [ZigZag   首尾配对] 各 Rank 计算对={work_zigzag} -> 负载偏斜比 = {skew_zigzag:.2f}x (完美 1.00x 均衡!)")
    assert skew_contig > 6.5
    assert abs(skew_zigzag - 1.0) < 1e-6
    print("  [根治] Causal Context Parallel 必选 ZigZag 对称配对 {r, 2P-1-r} 消除木桶短板。\n")


def drill_2_moe_routing_collapse_and_small_batch_dilution() -> None:
    """Fault 2: Without Aux-Free balancing, hotspot experts overload 3x+, while low-batch MoE reads huge weights for tiny B_expert."""
    print("=== Drill 2: MoE 无均衡路由坍塌 + 小并发 Decode 单专家 Batch 稀释陷阱 ===")
    torch.manual_seed(7)
    pop_bias = torch.linspace(-1.5, 1.5, 64)
    steps = [torch.randn(2048, 64) * 0.5 + pop_bias for _ in range(180)]

    no_bal = aux_free_router_balance(steps, top_k=4, gamma=0.005, use_aux_free=False)
    aux_free = aux_free_router_balance(steps, top_k=4, gamma=0.005, use_aux_free=True)

    print(f"  [无均衡 Router]   热点过载 Max/Avg: {no_bal['initial_max_to_avg']:.2f}x -> {no_bal['final_max_to_avg']:.2f}x (持续热点 OOM!)")
    print(f"  [DeepSeek AuxFree] 热点过载 Max/Avg: {aux_free['initial_max_to_avg']:.2f}x -> {aux_free['final_max_to_avg']:.2f}x (压近 1.0x!)")
    assert no_bal["final_max_to_avg"] > 3.0
    assert aux_free["final_max_to_avg"] < 1.50

    # Coupon-collector bandwidth dilution on DeepSeek-V3-like MoE (E=256, K=8) at B_global=32
    m = moe_decode_expert_batch_model(
        b_global=32, num_experts=256, top_k=8, expert_weight_bytes=50_000_000, hbm_bw_bytes_s=3.35e12
    )
    print(f"  [MoE Decode B=32] 单专家期望仅 {m['b_expert_expected']:.1f} tok，却触发 {m['expected_active_experts']:.1f}/256 个专家 HBM 搬运!")
    assert m["b_expert_expected"] == 1.0 and m["expected_active_experts"] > 150.0
    print("  [根治] 训练用 Aux-Free 动态偏置稳负载；Decode 推理采用 PD 分离 + 超大 EP 聚拢大全局 Batch。\n")


if __name__ == "__main__":
    drill_1_contiguous_causal_cp_7x_straggler()
    drill_2_moe_routing_collapse_and_small_batch_dilution()
    print("All MoE & Context Parallelism fault drills completed cleanly.")
