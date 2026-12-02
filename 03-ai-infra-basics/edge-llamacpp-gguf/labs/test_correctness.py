import importlib
import os
import sys
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

quantize_q8_0 = mod.quantize_q8_0
dequantize_q8_0 = mod.dequantize_q8_0
quantize_q4_k_superblock = mod.quantize_q4_k_superblock
dequantize_q4_k_superblock = mod.dequantize_q4_k_superblock
estimate_gguf_mmap_footprint = mod.estimate_gguf_mmap_footprint
plan_moe_hybrid_offload = mod.plan_moe_hybrid_offload


class TestEdgeLlamaCppGGUF(unittest.TestCase):
    def test_q8_0_roundtrip_accuracy_and_zero_block_safety(self):
        torch.manual_seed(0)
        w = torch.randn(4, 128) * 0.6
        w[2, 32:64] = 0.0  # All-zero block must not produce NaN

        qs, scales = quantize_q8_0(w, block_size=32)
        self.assertEqual(qs.dtype, torch.int8)
        self.assertEqual(tuple(qs.shape), (4, 4, 32))
        self.assertEqual(tuple(scales.shape), (4, 4))
        self.assertGreaterEqual(int(qs.min().item()), -127)
        self.assertLessEqual(int(qs.max().item()), 127)
        self.assertEqual(float(scales[2, 1].item()), 0.0)

        w_hat = dequantize_q8_0(qs, scales)
        self.assertEqual(tuple(w_hat.shape), tuple(w.shape))
        self.assertFalse(torch.isnan(w_hat).any().item())
        max_err = (w - w_hat).abs().max().item()
        self.assertLess(max_err, 0.03)

    def test_q4_k_superblock_nibble_packing_and_asymmetric_precision(self):
        torch.manual_seed(7)
        # Positive-biased distribution highlights Q4_K sub-block offset advantage
        w = torch.randn(2, 512) * 0.2 + 0.5
        w[1, 256:512] = 0.0  # All-zero super-block safety

        packed = quantize_q4_k_superblock(w)
        self.assertAlmostEqual(packed["bpw"], 4.5, places=6)
        self.assertEqual(packed["packed_q4"].dtype, torch.uint8)
        self.assertEqual(tuple(packed["packed_q4"].shape), (2, 2, 8, 16))
        self.assertLessEqual(int(packed["q_scales"].max().item()), 63)
        self.assertLessEqual(int(packed["q_mins"].max().item()), 63)

        w_hat = dequantize_q4_k_superblock(packed)
        self.assertEqual(tuple(w_hat.shape), (2, 512))
        self.assertFalse(torch.isnan(w_hat).any().item())
        self.assertEqual(float(w_hat[1, 256:512].abs().max().item()), 0.0)

        mse_q4k = (w[0] - w_hat[0]).pow(2).mean().item()
        # Compare against naive symmetric 4-bit per-32 block
        b = w[0].view(-1, 32)
        sym_s = (b.abs().amax(dim=-1, keepdim=True) / 7.0).clamp_min(1e-12)
        w_sym = (torch.round(b / sym_s).clamp(-7, 7) * sym_s).reshape(-1)
        mse_sym = (w[0] - w_sym).pow(2).mean().item()
        self.assertLess(mse_q4k, mse_sym * 0.6)
        self.assertLess(mse_q4k, 0.005)

    def test_gguf_mmap_footprint_oom_and_thrashing_detection(self):
        # 70B Q4_K_M (~4.85 bpw) on 32 GB RAM + 16 GB VRAM
        # 0 GPU layers -> ~40 GiB in CPU RAM -> thrashing risk on 32 GB RAM!
        cpu_only = estimate_gguf_mmap_footprint(
            num_params_b=70.0,
            bpw=4.85,
            n_layers=80,
            n_kv_heads=8,
            head_dim=128,
            ctx_len=8192,
            kv_bytes=2.0,
            ram_gb=32.0,
            vram_gb=16.0,
            gpu_layers=0,
        )
        self.assertGreater(cpu_only["model_gib"], 39.0)
        self.assertGreater(cpu_only["kv_gib"], 2.4)
        self.assertFalse(cpu_only["vram_oom"])
        self.assertTrue(cpu_only["thrashing_risk"])

        # Offloading 40/80 layers to 16 GB VRAM causes VRAM OOM (~21 GiB > 16 GB)
        oom_case = estimate_gguf_mmap_footprint(
            num_params_b=70.0,
            bpw=4.85,
            n_layers=80,
            n_kv_heads=8,
            head_dim=128,
            ctx_len=8192,
            kv_bytes=2.0,
            ram_gb=64.0,
            vram_gb=16.0,
            gpu_layers=40,
        )
        self.assertTrue(oom_case["vram_oom"])
        self.assertFalse(oom_case["thrashing_risk"])

        # Offloading 24/80 layers with 64 GB RAM + 16 GB VRAM fits cleanly
        healthy = estimate_gguf_mmap_footprint(
            num_params_b=70.0,
            bpw=4.85,
            n_layers=80,
            n_kv_heads=8,
            head_dim=128,
            ctx_len=8192,
            kv_bytes=2.0,
            ram_gb=64.0,
            vram_gb=16.0,
            gpu_layers=24,
        )
        self.assertFalse(healthy["vram_oom"])
        self.assertFalse(healthy["thrashing_risk"])
        self.assertAlmostEqual(
            healthy["gpu_vram_gib"] + healthy["cpu_ram_gib"],
            healthy["model_gib"] + healthy["kv_gib"],
            places=5,
        )

    def test_moe_hybrid_offload_hot_priority_and_speedup_over_pcie_streaming(self):
        # DeepSeek-R1-like 60-layer MoE: dense (MLA + Shared) = 0.25 GB/layer (15 GB total),
        # routed experts = 6.0 GB/layer (360 GB total), active ratio = 8/256 = 0.03125
        layers = [
            {"name": f"layer_{i}", "dense_gb": 0.25, "routed_experts_gb": 6.0, "is_moe": True}
            for i in range(60)
        ]
        plan = plan_moe_hybrid_offload(
            layers,
            vram_budget_gb=22.0,
            gpu_bw_gbs=1000.0,
            cpu_bw_gbs=160.0,
            pcie_bw_gbs=24.0,
            active_expert_ratio=8.0 / 256.0,
            activation_mb_per_layer=0.064,
        )
        # All 60 layers' dense hot components (15 GB) MUST land on GPU first;
        # remaining 7 GB fits exactly 1 layer's routed experts (6 GB) on GPU, 59 on CPU.
        self.assertEqual(plan["gpu_dense_layers"], 60)
        self.assertEqual(plan["gpu_routed_layers"], 1)
        self.assertEqual(plan["cpu_routed_layers"], 59)
        self.assertAlmostEqual(plan["vram_used_gb"], 21.0, places=5)
        self.assertLessEqual(plan["vram_used_gb"], 22.0)
        # CPU in-place compute at 160 GB/s beats naive PCIe 24 GB/s streaming by > 5x!
        self.assertGreater(plan["speedup_vs_naive"], 5.0)
        self.assertLess(plan["hybrid_compute_ms"], 100.0)


if __name__ == "__main__":
    unittest.main()
