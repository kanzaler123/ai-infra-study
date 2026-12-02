"""Stage 4 Lab (Kata Exercise): Rail-Optimized Fat-Tree, GPU SDC/NCCL Diagnostics, Async Checkpointing & K8s Gang Scheduler.

运行验证：
  python scripts/run-labs.py --node cluster-net-fault-k8s --mode exercise
核对参考答案：
  python scripts/run-labs.py --node cluster-net-fault-k8s --mode solution
"""

from __future__ import annotations


def simulate_rail_topology_comm(
    src_node: int,
    src_gpu: int,
    dst_node: int,
    dst_gpu: int,
    payload_mb: float,
    *,
    nodes_per_pod: int = 32,
    nvlink_bw_gbs: float = 900.0,
    nic_bw_gbs: float = 50.0,
    switch_hop_us: float = 1.2,
    spine_oversub_factor: float = 1.0,
) -> dict:
    """Model point-to-point transfer tier, switch hops, effective BW, and latency on a Rail-Optimized Fat-Tree.

    Tiers:
      - `src_node == dst_node`:
          tier="intra_node_nvlink", hops=0, eff_bw_gbs=nvlink_bw_gbs
      - Different node, same pod (`src_node // nodes_per_pod == dst_node // nodes_per_pod`) & same rail (`src_gpu == dst_gpu`):
          tier="same_rail_leaf", hops=1, eff_bw_gbs=nic_bw_gbs
      - Different node, same pod, different rail (`src_gpu != dst_gpu`):
          tier="cross_rail_spine", hops=3, eff_bw_gbs=nic_bw_gbs / spine_oversub_factor
      - Cross pod (`src_node // nodes_per_pod != dst_node // nodes_per_pod`):
          tier="cross_pod_core", hops=5, eff_bw_gbs=nic_bw_gbs / spine_oversub_factor

    Latency formula (milliseconds):
      `latency_ms = ((payload_mb / 1024.0) / eff_bw_gbs) * 1000.0 + (hops * switch_hop_us) / 1000.0`.
    Return dict: `{"tier": str, "hops": int, "eff_bw_gbs": float, "latency_ms": float}`.
    """
    # TODO(Kata): 实现 Rail-Optimized Fat-Tree 四级通信路径判定、跳数与有效带宽延迟计算
    raise NotImplementedError("TODO(Kata): implement simulate_rail_topology_comm")


def diagnose_cluster_faults(
    rank_metrics: list[dict],
    *,
    straggler_ratio: float = 1.5,
    sdc_mad_thresh: float = 6.0,
) -> dict:
    """Classify large-scale training cluster faults across hardware ECC/XID, NCCL hangs, stragglers, and SDC.

    Each record in `rank_metrics` contains:
      {"rank": int, "node": str, "xid_errors": list[int], "ecc_dbe": int,
       "step_time_ms": float, "grad_checksum": float, "heartbeat_age_s": float}

    Classification rules:
      1. `hardware_fault_ranks`: `ecc_dbe > 0` or `len(xid_errors) > 0`.
      2. `nccl_hang_ranks`: `heartbeat_age_s > 60.0`.
      3. Consider baseline-eligible ranks (neither hardware-faulted nor hung):
         - `straggler_ranks`: `step_time_ms > median(step_times) * straggler_ratio`.
         - `sdc_suspect_ranks`: using median & MAD of `grad_checksum` over baseline-eligible ranks,
           flag ranks where `abs(val - med) > sdc_mad_thresh * max(1.4826 * mad, 1e-6)`.
      4. `cordon_nodes`: sorted unique list of node names hosting any rank in the 4 fault lists.

    Return dict with sorted lists:
      "hardware_fault_ranks", "nccl_hang_ranks", "straggler_ranks", "sdc_suspect_ranks", "cordon_nodes".
    """
    # TODO(Kata): 实现结合 XID/ECC、心跳超时、中位数慢卡与鲁棒 MAD 静默错误(SDC)的故障定责器
    raise NotImplementedError("TODO(Kata): implement diagnose_cluster_faults")


def evaluate_async_checkpointing(
    *,
    num_nodes: int,
    node_mtbf_hours: float,
    ckpt_size_gb_per_node: float,
    pcie_bw_gbs: float,
    storage_bw_gbs: float,
    recovery_minutes: float,
    mode: str = "async",
) -> dict:
    """Compute cluster MTBF, Young-Daly optimal checkpoint interval, and Goodput (ETTR) for sync vs async ckpt.

    - `cluster_mtbf_hours = node_mtbf_hours / num_nodes`; `tf_min = cluster_mtbf_hours * 60.0`.
    - `mode == "sync"`: GPU stalls while flushing to remote storage -> `stall_min = (ckpt_size_gb_per_node / storage_bw_gbs) / 60.0`.
    - `mode == "async"`: GPU stalls only for fast PCIe copy to Host RAM -> `stall_min = (ckpt_size_gb_per_node / pcie_bw_gbs) / 60.0`.
    - `optimal_interval_min = max(sqrt(2.0 * stall_min * tf_min), 2.0 * stall_min)`.
    - `ettr = (1.0 - stall_min / optimal_interval_min) / (1.0 + (0.5 * optimal_interval_min + recovery_minutes) / tf_min)`.

    Return dict:
      "mode", "cluster_mtbf_hours", "stall_minutes", "optimal_interval_min", "ettr".
    """
    # TODO(Kata): 实现万卡联合 MTBF、Young-Daly 最优周期与同步/两阶段异步检查点 ETTR 模型
    raise NotImplementedError("TODO(Kata): implement evaluate_async_checkpointing")


def schedule_k8s_gang_jobs(
    nodes: list[dict],
    jobs: list[dict],
) -> dict:
    """All-or-Nothing topology-aware Kubernetes Gang Scheduler (Volcano / Kueue style).

    Inputs:
      - `nodes`: `[{"name": str, "free_gpus": int, "rail_group": str}, ...]`
      - `jobs`: `[{"job_id": str, "priority": int, "num_pods": int, "gpus_per_pod": int}, ...]`

    Scheduling rules:
      1. Process jobs in descending `priority` order (tie-break by input order).
      2. A job is scheduled ONLY IF all `num_pods` pods can be placed atomically (each pod requires
         `gpus_per_pod` on a single node; a node may host multiple pods if it has enough free GPUs).
         If not all pods fit, roll back all tentative reservations and put `job_id` into `pending` (ZERO partial allocation!).
      3. Topology-aware preference: first try placing ALL pods of the job inside a single `rail_group`
         (checking rail groups with smallest sufficient total capacity first, bin-packing onto nodes with
         smallest fitting `free_gpus` first). If no single `rail_group` can fit the whole gang, fall back
         to cluster-wide bin-packing across all nodes.
      4. `allocated_gpu_util = total_allocated_gpus / total_initial_gpus` (0.0 if cluster has 0 GPUs).

    Return dict:
      "scheduled" (`dict[job_id, list[node_name]]`), "pending" (`list[job_id]`),
      "remaining_gpus" (`dict[node_name, int]`), "allocated_gpu_util" (`float`).
    """
    # TODO(Kata): 实现优先级 + Rail 拓扑亲和 + 原子 All-or-Nothing 的 K8s Gang 调度器
    raise NotImplementedError("TODO(Kata): implement schedule_k8s_gang_jobs")
