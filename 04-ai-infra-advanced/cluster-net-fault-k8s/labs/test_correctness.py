import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

simulate_rail_topology_comm = mod.simulate_rail_topology_comm
diagnose_cluster_faults = mod.diagnose_cluster_faults
evaluate_async_checkpointing = mod.evaluate_async_checkpointing
schedule_k8s_gang_jobs = mod.schedule_k8s_gang_jobs


class TestClusterNetFaultK8s(unittest.TestCase):
    def test_rail_optimized_fat_tree_tiers_hops_and_latency_ordering(self):
        # 64 MB tensor transfer across all 4 topological tiers
        intra = simulate_rail_topology_comm(0, 0, 0, 3, 64.0, nodes_per_pod=32, spine_oversub_factor=2.0)
        rail = simulate_rail_topology_comm(0, 2, 15, 2, 64.0, nodes_per_pod=32, spine_oversub_factor=2.0)
        spine = simulate_rail_topology_comm(0, 2, 15, 5, 64.0, nodes_per_pod=32, spine_oversub_factor=2.0)
        core = simulate_rail_topology_comm(0, 2, 40, 2, 64.0, nodes_per_pod=32, spine_oversub_factor=2.0)

        self.assertEqual((intra["tier"], intra["hops"]), ("intra_node_nvlink", 0))
        self.assertEqual((rail["tier"], rail["hops"]), ("same_rail_leaf", 1))
        self.assertEqual((spine["tier"], spine["hops"]), ("cross_rail_spine", 3))
        self.assertEqual((core["tier"], core["hops"]), ("cross_pod_core", 5))

        # NVLink << Same-Rail Leaf < Cross-Rail Spine < Cross-Pod Core
        self.assertLess(intra["latency_ms"], rail["latency_ms"])
        self.assertLess(rail["latency_ms"], spine["latency_ms"])
        self.assertLess(spine["latency_ms"], core["latency_ms"])
        self.assertAlmostEqual(spine["eff_bw_gbs"], rail["eff_bw_gbs"] / 2.0, places=6)

    def test_cluster_fault_diagnostics_ecc_hang_straggler_and_sdc(self):
        # 16 ranks across 8 nodes: inject all 4 distinct production failure modes
        metrics = []
        for r in range(16):
            metrics.append({
                "rank": r,
                "node": f"node-{r // 2}",
                "xid_errors": [48] if r == 1 else [],
                "ecc_dbe": 2 if r == 1 else 0,
                "step_time_ms": 210.0 if r == 6 else (100.0 + (r % 3) * 0.5),
                "grad_checksum": 9.876 if r == 11 else (1.500 + (r % 2) * 0.001),
                "heartbeat_age_s": 125.0 if r == 14 else 1.2,
            })

        diag = diagnose_cluster_faults(metrics, straggler_ratio=1.5, sdc_mad_thresh=6.0)
        self.assertEqual(diag["hardware_fault_ranks"], [1])
        self.assertEqual(diag["straggler_ranks"], [6])
        self.assertEqual(diag["sdc_suspect_ranks"], [11])
        self.assertEqual(diag["nccl_hang_ranks"], [14])
        self.assertEqual(diag["cordon_nodes"], ["node-0", "node-3", "node-5", "node-7"])

    def test_async_checkpointing_beats_sync_on_16k_gpu_goodput(self):
        # 2,048 8-GPU nodes (16,384 GPUs), single-node MTBF 4320h -> cluster MTBF ~2.11h
        sync_res = evaluate_async_checkpointing(
            num_nodes=2048,
            node_mtbf_hours=4320.0,
            ckpt_size_gb_per_node=60.0,
            pcie_bw_gbs=25.0,
            storage_bw_gbs=0.25,
            recovery_minutes=5.0,
            mode="sync",
        )
        async_res = evaluate_async_checkpointing(
            num_nodes=2048,
            node_mtbf_hours=4320.0,
            ckpt_size_gb_per_node=60.0,
            pcie_bw_gbs=25.0,
            storage_bw_gbs=0.25,
            recovery_minutes=5.0,
            mode="async",
        )
        self.assertAlmostEqual(async_res["cluster_mtbf_hours"], 4320.0 / 2048.0, places=6)
        self.assertLess(async_res["stall_minutes"], 0.1)  # ~2.4 seconds
        self.assertGreater(sync_res["stall_minutes"], 3.5)  # 4 minutes
        self.assertLess(async_res["optimal_interval_min"], sync_res["optimal_interval_min"] * 0.2)
        self.assertGreater(async_res["ettr"], 0.92)
        self.assertGreater(async_res["ettr"] - sync_res["ettr"], 0.15)

    def test_k8s_gang_scheduler_prevents_deadlock_and_packs_by_rail_group(self):
        nodes = [
            {"name": "r0-n0", "free_gpus": 8, "rail_group": "rail-0"},
            {"name": "r0-n1", "free_gpus": 8, "rail_group": "rail-0"},
            {"name": "r1-n0", "free_gpus": 8, "rail_group": "rail-1"},
            {"name": "r1-n1", "free_gpus": 8, "rail_group": "rail-1"},
        ]
        jobs = [
            {"job_id": "train-small", "priority": 50, "num_pods": 2, "gpus_per_pod": 8},   # 16 GPUs -> single rail!
            {"job_id": "train-giant", "priority": 100, "num_pods": 3, "gpus_per_pod": 8},  # 24 GPUs -> top priority!
            {"job_id": "eval-tiny", "priority": 10, "num_pods": 1, "gpus_per_pod": 8},     # 8 GPUs -> fits remaining!
        ]
        res = schedule_k8s_gang_jobs(nodes, jobs)
        # Highest priority `train-giant` (24 GPUs) scheduled first; `train-small` (16 GPUs) cannot fit in remaining 8 GPUs -> pending (NO partial leak!); `eval-tiny` (8 GPUs) fills remaining 8 GPUs -> 100% util!
        self.assertIn("train-giant", res["scheduled"])
        self.assertEqual(len(res["scheduled"]["train-giant"]), 3)
        self.assertEqual(res["pending"], ["train-small"])
        self.assertIn("eval-tiny", res["scheduled"])
        self.assertAlmostEqual(res["allocated_gpu_util"], 1.0, places=6)

        # Verify single-rail locality preference when a 16-GPU job lands on empty 2-rail cluster
        res2 = schedule_k8s_gang_jobs(
            nodes, [{"job_id": "rail-local", "priority": 10, "num_pods": 2, "gpus_per_pod": 8}]
        )
        placed_nodes = res2["scheduled"]["rail-local"]
        node_to_rg = {n["name"]: n["rail_group"] for n in nodes}
        self.assertEqual(len({node_to_rg[n] for n in placed_nodes}), 1)


if __name__ == "__main__":
    unittest.main()
