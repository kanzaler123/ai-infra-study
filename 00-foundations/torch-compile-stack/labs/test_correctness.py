import importlib
import os
import unittest

import torch
import torch.nn as nn

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
inspect_dynamo_graph_breaks = mod.inspect_dynamo_graph_breaks
capture_fx_op_sequence = mod.capture_fx_op_sequence
estimate_hbm_traffic = mod.estimate_hbm_traffic
detect_recompilation_thrash = mod.detect_recompilation_thrash
plan_min_cut_rematerialization = mod.plan_min_cut_rematerialization


class TinyBlock(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        self.fc = nn.Linear(8, 8)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return torch.relu(self.fc(x) + 1.0)


class TestTorchCompileStack(unittest.TestCase):
    def test_dynamo_explain_detects_clean_vs_graph_break(self):
        def clean_fn(x: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
            return torch.relu(x * 2.0 + b)

        def broken_fn(x: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
            y = x * 2.0 + b
            if y.sum().item() > 0.0:
                return torch.relu(y)
            return y + 1.0

        x = torch.ones(2, 4)
        b = torch.ones(4)

        clean_res = inspect_dynamo_graph_breaks(clean_fn, x, b)
        self.assertTrue(clean_res["is_fullgraph"])
        self.assertEqual(clean_res["graph_count"], 1)
        self.assertEqual(clean_res["graph_break_count"], 0)
        self.assertEqual(clean_res["break_reasons"], [])
        self.assertGreaterEqual(clean_res["op_count"], 3)

        broken_res = inspect_dynamo_graph_breaks(broken_fn, x, b)
        self.assertFalse(broken_res["is_fullgraph"])
        self.assertGreaterEqual(broken_res["graph_break_count"], 1)
        self.assertGreaterEqual(broken_res["graph_count"], 2)
        self.assertTrue(any("item" in r.lower() for r in broken_res["break_reasons"]))

    def test_capture_fx_op_sequence(self):
        nodes = capture_fx_op_sequence(TinyBlock())
        self.assertEqual(len(nodes), 3)  # fc, add, relu
        self.assertEqual(nodes[0]["op"], "call_module")
        self.assertEqual(nodes[0]["target"], "fc")
        self.assertEqual(nodes[0]["num_inputs"], 1)
        self.assertEqual(nodes[1]["op"], "call_function")
        self.assertEqual(nodes[2]["op"], "call_function")

    def test_hbm_traffic_fusion_and_matmul_barrier(self):
        # 4 fusible pointwise ops: eager = 1 + 2*3 + 1 + (1+1+0+1) = 11 transfers
        # fused = 1 + 1 + 3 = 5 transfers -> ratio = 2.2
        pure_chain = [
            {"name": "add_bias", "extra_reads": 1, "fusible": True},
            {"name": "mul_scale", "extra_reads": 1, "fusible": True},
            {"name": "gelu", "extra_reads": 0, "fusible": True},
            {"name": "add_res", "extra_reads": 1, "fusible": True},
        ]
        res = estimate_hbm_traffic(pure_chain, num_elements=1024, dtype_bytes=2)
        self.assertEqual(res["fused_kernel_count"], 1)
        self.assertEqual(res["eager_bytes"], 11 * 2048)
        self.assertEqual(res["fused_bytes"], 5 * 2048)
        self.assertEqual(res["saved_bytes"], 6 * 2048)
        self.assertAlmostEqual(res["traffic_reduction_ratio"], 11 / 5, places=6)

        # Insert non-fusible matmul barrier in the middle -> 3 fused kernels
        with_barrier = [
            {"name": "pre_norm", "extra_reads": 1, "fusible": True},
            {"name": "pre_scale", "extra_reads": 0, "fusible": True},
            {"name": "gemm", "extra_reads": 1, "fusible": False},
            {"name": "post_bias", "extra_reads": 1, "fusible": True},
            {"name": "post_relu", "extra_reads": 0, "fusible": True},
        ]
        res_b = estimate_hbm_traffic(with_barrier, num_elements=512, dtype_bytes=2)
        self.assertEqual(res_b["fused_kernel_count"], 3)
        self.assertLess(res_b["fused_bytes"], res_b["eager_bytes"])

        with self.assertRaises(ValueError):
            estimate_hbm_traffic([], 1024, 2)

    def test_recompilation_thrash_and_zero_one_specialization(self):
        trace = [(1, 128), (4, 128), (4, 130), (8, 256), (1, 512), (16, 1024)]
        static_res = detect_recompilation_thrash(trace, dynamic_dims=None)
        self.assertEqual(static_res["compile_count"], 6)
        self.assertEqual(static_res["cache_hits"], 0)

        # Mark batch (0) and seq (1) dynamic:
        # (1, 128) -> (1, "SymInt") [compile step 0]
        # (4, 128) -> ("SymInt", "SymInt") [compile step 1]
        # (4, 130), (8, 256), (16, 1024) -> hit ("SymInt", "SymInt")
        # (1, 512) -> hit (1, "SymInt")
        dyn_res = detect_recompilation_thrash(trace, dynamic_dims={0, 1})
        self.assertEqual(dyn_res["compile_count"], 2)
        self.assertEqual(dyn_res["cache_hits"], 4)
        self.assertEqual(dyn_res["recompiled_steps"], [0, 1])

    def test_min_cut_rematerialization_prefers_cheap_pointwise(self):
        ops = [
            {"name": "gemm_qkv", "activation_bytes": 1000, "recompute_cost": 50.0, "is_cheap_pointwise": False},
            {"name": "gelu_act", "activation_bytes": 800, "recompute_cost": 1.6, "is_cheap_pointwise": True},
            {"name": "dropout_mask", "activation_bytes": 400, "recompute_cost": 0.4, "is_cheap_pointwise": True},
            {"name": "silu_gate", "activation_bytes": 600, "recompute_cost": 3.0, "is_cheap_pointwise": True},
        ]
        # Total = 2800. Budget = 1700 -> need to shed >= 1100 bytes.
        # Cost/byte: dropout_mask = 0.001, gelu_act = 0.002, silu_gate = 0.005.
        plan = plan_min_cut_rematerialization(ops, memory_budget_bytes=1700)
        self.assertTrue(plan["within_budget"])
        self.assertEqual(plan["recomputed_ops"], ["dropout_mask", "gelu_act"])
        self.assertEqual(plan["saved_ops"], ["gemm_qkv", "silu_gate"])
        self.assertEqual(plan["saved_bytes"], 1600)
        self.assertAlmostEqual(plan["recompute_cost_total"], 2.0, places=5)

        # Even if budget < gemm_qkv, non-pointwise gemm_qkv must never be recomputed
        tight = plan_min_cut_rematerialization(ops, memory_budget_bytes=500)
        self.assertFalse(tight["within_budget"])
        self.assertIn("gemm_qkv", tight["saved_ops"])


if __name__ == "__main__":
    unittest.main()
