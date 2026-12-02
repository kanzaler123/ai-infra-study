import importlib
import os
import sys
import unittest
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

route_prefix_aware_bounded = mod.route_prefix_aware_bounded
batched_multi_lora_forward = mod.batched_multi_lora_forward
plan_epd_cluster_sizing = mod.plan_epd_cluster_sizing


class TestClusterRoutingEPD(unittest.TestCase):
    def test_prefix_aware_routing_prefers_cached_worker_when_healthy(self):
        req = [10, 20, 30, 40, 50, 60, 70, 80]
        workers = [
            {"worker_id": "w0", "cached_prefixes": [[10, 20]], "active_load": 1.0, "capacity": 10.0},
            {"worker_id": "w1", "cached_prefixes": [[10, 20, 30, 40, 50, 60]], "active_load": 4.0, "capacity": 10.0},
            {"worker_id": "w2", "cached_prefixes": [[99, 98, 97]], "active_load": 0.0, "capacity": 10.0},
        ]
        res = route_prefix_aware_bounded(req, workers, alpha=0.7, max_load_ratio=0.85)
        self.assertEqual(res["worker_id"], "w1")
        self.assertEqual(res["matched_tokens"], 6)
        self.assertAlmostEqual(res["match_ratio"], 0.75, places=6)
        self.assertFalse(res["overloaded_fallback"])

    def test_bounded_load_guardrail_sheds_hotspot_and_handles_saturation(self):
        req = [1, 2, 3, 4, 5, 6, 7, 8]
        workers = [
            {"worker_id": "hot-w0", "cached_prefixes": [req], "active_load": 9.0, "capacity": 10.0},  # 90% >= 85%!
            {"worker_id": "warm-w1", "cached_prefixes": [[1, 2, 3, 4]], "active_load": 5.0, "capacity": 10.0},
            {"worker_id": "cold-w2", "cached_prefixes": [], "active_load": 1.0, "capacity": 10.0},
        ]
        # Must reject overloaded hot-w0 and pick warm-w1 (0.7*0.5 + 0.3*0.5 = 0.50 < cold-w2 0.7*1.0 + 0.3*0.1 = 0.73)
        res = route_prefix_aware_bounded(req, workers, alpha=0.7, max_load_ratio=0.85)
        self.assertEqual(res["worker_id"], "warm-w1")
        self.assertFalse(res["overloaded_fallback"])

        # All workers saturated (>= 85%) -> graceful fallback without crashing!
        saturated = [
            {"worker_id": "s0", "cached_prefixes": [req], "active_load": 9.5, "capacity": 10.0},
            {"worker_id": "s1", "cached_prefixes": [], "active_load": 8.8, "capacity": 10.0},
        ]
        sat_res = route_prefix_aware_bounded(req, saturated, alpha=0.7, max_load_ratio=0.85)
        self.assertTrue(sat_res["overloaded_fallback"])
        self.assertEqual(sat_res["worker_id"], "s0")

    def test_multi_lora_batched_forward_exact_equivalence_with_heterogeneous_ranks(self):
        torch.manual_seed(11)
        B, d_in, d_out = 9, 48, 32
        x = torch.randn(B, d_in)
        w0 = torch.randn(d_out, d_in) * 0.2
        adapters = {
            "tenant_r4": {"A": torch.randn(4, d_in) * 0.15, "B": torch.randn(d_out, 4) * 0.15, "scaling": 2.0},
            "tenant_r16": {"A": torch.randn(16, d_in) * 0.15, "B": torch.randn(d_out, 16) * 0.15, "scaling": 0.5},
            "tenant_r8": {"A": torch.randn(8, d_in) * 0.15, "B": torch.randn(d_out, 8) * 0.15, "scaling": 1.25},
        }
        adapter_ids = ["tenant_r4", None, "tenant_r16", "tenant_r4", "tenant_r8", None, "tenant_r16", "tenant_r8", None]

        y_batched = batched_multi_lora_forward(x, w0, adapter_ids, adapters)

        # Reference: explicit merged weight per request
        y_ref_rows = []
        for i, aid in enumerate(adapter_ids):
            if aid is None:
                y_ref_rows.append(x[i] @ w0.T)
            else:
                ad = adapters[aid]
                w_merged = w0 + ad["scaling"] * (ad["B"] @ ad["A"])
                y_ref_rows.append(x[i] @ w_merged.T)
        y_ref = torch.stack(y_ref_rows, dim=0)

        self.assertEqual(tuple(y_batched.shape), (B, d_out))
        self.assertTrue(torch.allclose(y_batched, y_ref, atol=1e-5, rtol=1e-4))

    def test_epd_cluster_sizing_scales_independently_and_reduces_cost(self):
        # Image-heavy multimodal traffic: 20 req/s, 8 images/req (576 visual tokens/img), cheap L40S for Encode ($1.2/hr)
        # vs expensive H100 for Prefill ($4.0/hr) and Decode ($3.2/hr)
        mm = plan_epd_cluster_sizing(
            req_per_sec=20.0,
            avg_images_per_req=8.0,
            avg_text_tokens=512.0,
            tokens_per_image=576,
            avg_output_tokens=256.0,
            e_img_per_sec=20.0,
            p_tok_per_sec=20_000.0,
            d_tok_per_sec=2_500.0,
            e_cost_per_hr=1.2,
            p_cost_per_hr=4.0,
            d_cost_per_hr=3.2,
            target_util=0.8,
        )
        self.assertAlmostEqual(mm["total_prefill_tokens_per_req"], 512.0 + 8 * 576, places=5)
        self.assertEqual(mm["n_encode"], 10)   # ceil(160 / (0.8 * 20)) = 10 cheap E GPUs
        self.assertEqual(mm["n_prefill"], 7)   # ceil(20 * 5120 / 16000) = 7
        self.assertEqual(mm["n_decode"], 3)    # ceil(20 * 256 / 2000) = 3
        self.assertLess(mm["epd_hourly_cost"], mm["colocated_hourly_cost"])
        self.assertGreater(mm["cost_saving_ratio"], 0.30)

        # Text-only workload: n_encode MUST drop cleanly to 0!
        text_only = plan_epd_cluster_sizing(
            req_per_sec=20.0,
            avg_images_per_req=0.0,
            avg_text_tokens=1024.0,
            tokens_per_image=576,
            avg_output_tokens=256.0,
            e_img_per_sec=20.0,
            p_tok_per_sec=20_000.0,
            d_tok_per_sec=2_500.0,
            e_cost_per_hr=1.2,
            p_cost_per_hr=4.0,
            d_cost_per_hr=3.2,
            target_util=0.8,
        )
        self.assertEqual(text_only["n_encode"], 0)
        self.assertEqual(text_only["n_prefill"], 2)


if __name__ == "__main__":
    unittest.main()
