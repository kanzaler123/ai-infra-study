"""Stage 4 Lab (Reference Solution): Rail-Optimized Fat-Tree, GPU SDC/NCCL Diagnostics, Async Checkpointing & K8s Gang Scheduler."""

from __future__ import annotations

import math
import statistics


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
    if src_node == dst_node:
        tier = "intra_node_nvlink"
        hops = 0
        eff_bw_gbs = float(nvlink_bw_gbs)
    elif (src_node // nodes_per_pod) == (dst_node // nodes_per_pod) and src_gpu == dst_gpu:
        tier = "same_rail_leaf"
        hops = 1
        eff_bw_gbs = float(nic_bw_gbs)
    elif (src_node // nodes_per_pod) == (dst_node // nodes_per_pod):
        tier = "cross_rail_spine"
        hops = 3
        eff_bw_gbs = float(nic_bw_gbs) / float(spine_oversub_factor)
    else:
        tier = "cross_pod_core"
        hops = 5
        eff_bw_gbs = float(nic_bw_gbs) / float(spine_oversub_factor)

    payload_gb = float(payload_mb) / 1024.0
    latency_ms = (payload_gb / eff_bw_gbs) * 1000.0 + (hops * float(switch_hop_us)) / 1000.0
    return {
        "tier": tier,
        "hops": hops,
        "eff_bw_gbs": eff_bw_gbs,
        "latency_ms": latency_ms,
    }


def diagnose_cluster_faults(
    rank_metrics: list[dict],
    *,
    straggler_ratio: float = 1.5,
    sdc_mad_thresh: float = 6.0,
) -> dict:
    hw_faults: set[int] = set()
    nccl_hangs: set[int] = set()
    rank_to_node: dict[int, str] = {}

    for rec in rank_metrics:
        r = int(rec["rank"])
        rank_to_node[r] = str(rec["node"])
        if int(rec.get("ecc_dbe", 0)) > 0 or len(rec.get("xid_errors", [])) > 0:
            hw_faults.add(r)
        if float(rec.get("heartbeat_age_s", 0.0)) > 60.0:
            nccl_hangs.add(r)

    eligible = [
        rec
        for rec in rank_metrics
        if int(rec["rank"]) not in hw_faults and int(rec["rank"]) not in nccl_hangs
    ]

    stragglers: set[int] = set()
    sdc_suspects: set[int] = set()

    if eligible:
        step_times = [float(rec["step_time_ms"]) for rec in eligible]
        med_time = statistics.median(step_times)
        for rec in eligible:
            if float(rec["step_time_ms"]) > med_time * straggler_ratio:
                stragglers.add(int(rec["rank"]))

        checksums = [float(rec["grad_checksum"]) for rec in eligible]
        med_cs = statistics.median(checksums)
        mad_cs = statistics.median([abs(v - med_cs) for v in checksums])
        rob_sigma = max(1.4826 * mad_cs, 1e-6)
        for rec in eligible:
            if abs(float(rec["grad_checksum"]) - med_cs) > sdc_mad_thresh * rob_sigma:
                sdc_suspects.add(int(rec["rank"]))

    all_bad_ranks = hw_faults | nccl_hangs | stragglers | sdc_suspects
    cordon_nodes = sorted({rank_to_node[r] for r in all_bad_ranks})

    return {
        "hardware_fault_ranks": sorted(hw_faults),
        "nccl_hang_ranks": sorted(nccl_hangs),
        "straggler_ranks": sorted(stragglers),
        "sdc_suspect_ranks": sorted(sdc_suspects),
        "cordon_nodes": cordon_nodes,
    }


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
    if mode not in ("sync", "async"):
        raise ValueError(f"Unsupported mode: {mode!r}; expected 'sync' or 'async'")
    cluster_mtbf_hours = float(node_mtbf_hours) / float(num_nodes)
    tf_min = cluster_mtbf_hours * 60.0
    bw = float(storage_bw_gbs) if mode == "sync" else float(pcie_bw_gbs)
    stall_min = (float(ckpt_size_gb_per_node) / bw) / 60.0
    optimal_interval_min = max(math.sqrt(2.0 * stall_min * tf_min), 2.0 * stall_min)
    ettr = (1.0 - stall_min / optimal_interval_min) / (
        1.0 + (0.5 * optimal_interval_min + float(recovery_minutes)) / tf_min
    )
    return {
        "mode": mode,
        "cluster_mtbf_hours": cluster_mtbf_hours,
        "stall_minutes": stall_min,
        "optimal_interval_min": optimal_interval_min,
        "ettr": ettr,
    }


def _try_pack_gang(
    candidate_nodes: list[str],
    free_map: dict[str, int],
    num_pods: int,
    gpus_per_pod: int,
) -> list[str] | None:
    tentative = {n: free_map[n] for n in candidate_nodes}
    assigned: list[str] = []
    for _ in range(num_pods):
        fitting = [n for n in candidate_nodes if tentative[n] >= gpus_per_pod]
        if not fitting:
            return None
        # Best-fit bin-packing: pick node with smallest remaining fitting free GPUs (tie-break by name)
        chosen = min(fitting, key=lambda n: (tentative[n], n))
        tentative[chosen] -= gpus_per_pod
        assigned.append(chosen)
    return assigned


def schedule_k8s_gang_jobs(
    nodes: list[dict],
    jobs: list[dict],
) -> dict:
    free_map: dict[str, int] = {str(n["name"]): int(n["free_gpus"]) for n in nodes}
    total_initial_gpus = sum(free_map.values())

    rail_groups: dict[str, list[str]] = {}
    for n in nodes:
        rg = str(n["rail_group"])
        rail_groups.setdefault(rg, []).append(str(n["name"]))
    all_node_names = [str(n["name"]) for n in nodes]

    ordered_jobs = sorted(
        enumerate(jobs),
        key=lambda item: (-int(item[1]["priority"]), item[0]),
    )

    scheduled: dict[str, list[str]] = {}
    pending: list[str] = []
    allocated_gpus = 0

    for _, job in ordered_jobs:
        jid = str(job["job_id"])
        num_pods = int(job["num_pods"])
        gpp = int(job["gpus_per_pod"])

        # Step 1: Try placing entire gang inside a single rail_group (smallest sufficient rail group first)
        placed: list[str] | None = None
        rg_candidates = sorted(
            rail_groups.items(),
            key=lambda kv: (sum(free_map[n] for n in kv[1]), kv[0]),
        )
        for _, rg_nodes in rg_candidates:
            res = _try_pack_gang(rg_nodes, free_map, num_pods, gpp)
            if res is not None:
                placed = res
                break

        # Step 2: Fall back to cluster-wide atomic gang placement
        if placed is None:
            placed = _try_pack_gang(all_node_names, free_map, num_pods, gpp)

        if placed is not None:
            for node_name in placed:
                free_map[node_name] -= gpp
            scheduled[jid] = placed
            allocated_gpus += num_pods * gpp
        else:
            pending.append(jid)

    util = (allocated_gpus / float(total_initial_gpus)) if total_initial_gpus > 0 else 0.0
    return {
        "scheduled": scheduled,
        "pending": pending,
        "remaining_gpus": free_map,
        "allocated_gpu_util": util,
    }
