"""Stage 4 Fault-Injection Drills: Unbounded Prefix Routing Hotspot Collapse & Naive Multi-Tenant Weight Duplication."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import route_prefix_aware_bounded


def drill_1_unbounded_prefix_routing_causes_hotspot_queue_avalanche() -> None:
    """Fault 1: Greedy prefix-only routing sends 20 hot-prefix requests to 1 worker while 3 peers sit idle."""
    print("=== Drill 1: 无界前缀路由引发热点单机排队雪崩 vs Bounded-Load 自动泄洪 ===")
    hot_prefix = list(range(100))

    # Simulation A: Unbounded greedy prefix routing (max_load_ratio = inf)
    w_unbounded = [
        {"worker_id": f"w{i}", "cached_prefixes": [hot_prefix] if i == 0 else [], "active_load": 0.0, "capacity": 10.0}
        for i in range(4)
    ]
    for _ in range(20):
        pick = route_prefix_aware_bounded(hot_prefix, w_unbounded, alpha=0.85, max_load_ratio=999.0)
        for w in w_unbounded:
            if w["worker_id"] == pick["worker_id"]:
                w["active_load"] += 1.0

    # Simulation B: Bounded-Load Prefix-Aware routing (cap at 80%, warm replicas automatically upon spill!)
    w_bounded = [
        {"worker_id": f"w{i}", "cached_prefixes": [hot_prefix] if i == 0 else [], "active_load": 0.0, "capacity": 10.0}
        for i in range(4)
    ]
    for _ in range(20):
        pick = route_prefix_aware_bounded(hot_prefix, w_bounded, alpha=0.85, max_load_ratio=0.80)
        for w in w_bounded:
            if w["worker_id"] == pick["worker_id"]:
                w["active_load"] += 1.0
                if hot_prefix not in w["cached_prefixes"]:
                    w["cached_prefixes"].append(hot_prefix)  # Automatic hot-prefix replication!

    loads_bad = [int(w["active_load"]) for w in w_unbounded]
    loads_ok = [int(w["active_load"]) for w in w_bounded]
    print(f"  [缺陷: 无界前缀路由] 各节点队列深度 = {loads_bad} -> w0 暴涨至 200% 过载雪崩, 其余节点完全闲置!")
    print(f"  [修复: Bounded-Load] 各节点队列深度 = {loads_ok} -> w0 封顶 80% 自动泄洪并热复制热点前缀!")
    assert max(loads_bad) >= 18 and max(loads_ok) <= 8
    print("  [根治] 集群路由必须设置负载水位上限警戒线（Dynamo / llm-d EPP），让热点前缀按压力自然水平复制。\n")


def drill_2_per_tenant_merged_models_vs_slora_shared_base_memory() -> None:
    """Fault 2: Merging 500 tenant LoRAs into separate 70B models explodes cluster VRAM by >300x."""
    print("=== Drill 2: 500 租户独立合并 70B 权重引发 70 TB 显存灾难 vs Multi-LoRA 共享基座 ===")
    n_tenants = 500
    base_70b_gb = 140.0
    lora_r16_gb = 0.165  # ~82M params in BF16 across all linear projections

    merged_total_gb = n_tenants * base_70b_gb
    slora_total_gb = base_70b_gb + n_tenants * lora_r16_gb
    gpu_80gb_merged = int(merged_total_gb / 80.0)
    gpu_80gb_slora = int((slora_total_gb + 79.9) / 80.0)

    print(f"  [缺陷: 逐租户合并独立部署] 总权重 = {merged_total_gb/1024:.1f} TB (仅装权重就需 {gpu_80gb_merged} 张 80GB H100!)")
    print(f"  [修复: S-LoRA 共享基座   ] 总权重 = {slora_total_gb:.1f} GB (仅需 {gpu_80gb_slora} 张卡 + Unified Paging, 节省 {merged_total_gb/slora_total_gb:.0f}x!)")
    assert merged_total_gb / slora_total_gb > 300.0
    print("  [根治] 共享基座一次大 GEMM + Punica SGMV 分组低秩计算 + (adapter_id, block_hash) 复合前缀缓存键。\n")


if __name__ == "__main__":
    drill_1_unbounded_prefix_routing_causes_hotspot_queue_avalanche()
    drill_2_per_tenant_merged_models_vs_slora_shared_base_memory()
    print("All Cluster Routing, Multi-LoRA & EPD fault drills completed cleanly.")
