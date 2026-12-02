"""Stage 4 Fault-Injection Drills: K8s Pod-by-Pod Deadlock & Synchronous Checkpoint Goodput Collapse."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import evaluate_async_checkpointing, schedule_k8s_gang_jobs


def drill_1_naive_pod_scheduler_deadlocks_two_distributed_jobs() -> None:
    """Fault 1: Without Gang Scheduling, two 32-GPU jobs split a 32-GPU cluster 16/16 and both deadlock."""
    print("=== Drill 1: 缺少 K8s Gang 调度导致两个 32 卡训练作业互相占卡 100% 死锁 ===")
    nodes = [{"name": f"gpu-node-{i}", "free_gpus": 8, "rail_group": "rail-0"} for i in range(4)]
    jobs = [
        {"job_id": "llama-pretrain-a", "priority": 10, "num_pods": 4, "gpus_per_pod": 8},
        {"job_id": "llama-pretrain-b", "priority": 10, "num_pods": 4, "gpus_per_pod": 8},
    ]

    # Buggy: round-robin pod-by-pod scheduler grants 2 nodes to A and 2 nodes to B -> neither reaches WORLD_SIZE=32!
    naive_a, naive_b = 2, 2
    effective_naive = 0.0  # Both jobs block forever inside ncclCommInitRank!

    # Fixed: Gang Scheduler atomically commits all 4 nodes to Job A and queues Job B cleanly
    gang = schedule_k8s_gang_jobs(nodes, jobs)
    print(f"  [缺陷: 逐 Pod 调度] A 占 {naive_a}/4 节点, B 占 {naive_b}/4 节点 -> 全部卡死在 NCCL 初始化, 有效算力 {effective_naive:.0%}!")
    print(f"  [修复: Gang 调度  ] scheduled={list(gang['scheduled'].keys())}, pending={gang['pending']} -> 有效利用率 {gang['allocated_gpu_util']:.0%}!")
    assert "llama-pretrain-a" in gang["scheduled"]
    assert gang["pending"] == ["llama-pretrain-b"]
    assert gang["allocated_gpu_util"] == 1.0
    print("  [根治] 分布式训练必须在 K8s 启用 Kueue/Volcano Gang Scheduling (All-or-Nothing) 并配合 Rail 拓扑亲和。\n")


def drill_2_sync_checkpointing_destroys_16k_gpu_goodput() -> None:
    """Fault 2: Synchronous checkpoint flushing to remote storage wastes >20% of a 16K-GPU cluster."""
    print("=== Drill 2: 万卡同步写远程存储导致 Goodput (ETTR) 断崖暴跌，两阶段异步检查点救回 18%+ 算力 ===")
    sync_r = evaluate_async_checkpointing(
        num_nodes=2048, node_mtbf_hours=4320.0, ckpt_size_gb_per_node=60.0,
        pcie_bw_gbs=25.0, storage_bw_gbs=0.25, recovery_minutes=5.0, mode="sync",
    )
    async_r = evaluate_async_checkpointing(
        num_nodes=2048, node_mtbf_hours=4320.0, ckpt_size_gb_per_node=60.0,
        pcie_bw_gbs=25.0, storage_bw_gbs=0.25, recovery_minutes=5.0, mode="async",
    )
    print(f"  [同步写对象存储  ] 停机={sync_r['stall_minutes']:.2f} min | 最优周期={sync_r['optimal_interval_min']:.1f} min | ETTR={sync_r['ettr']:.1%}")
    print(f"  [两阶段异步写RAM ] 停机={async_r['stall_minutes']*60:.1f} sec  | 最优周期={async_r['optimal_interval_min']:.1f} min | ETTR={async_r['ettr']:.1%}")
    assert async_r["ettr"] - sync_r["ettr"] > 0.15
    print("  [根治] 阶段一秒级拷入本机 Pinned RAM 立即续训，阶段二由 CPU 后台异步持久化（PyTorch DCP async_save / MegaScale）。\n")


if __name__ == "__main__":
    drill_1_naive_pod_scheduler_deadlocks_two_distributed_jobs()
    drill_2_sync_checkpointing_destroys_16k_gpu_goodput()
    print("All Cluster Network, Fault & K8s Scheduling fault drills completed cleanly.")
