import importlib
import math
import os
import sys
import unittest
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

pack_sequences_best_fit = mod.pack_sequences_best_fit
build_block_diagonal_causal_mask = mod.build_block_diagonal_causal_mask
compute_ce_with_z_loss = mod.compute_ce_with_z_loss
detect_loss_spikes = mod.detect_loss_spikes
plan_chinchilla_compute = mod.plan_chinchilla_compute


class TestDataPipelineStability(unittest.TestCase):
    def test_best_fit_sequence_packing_and_position_reset(self):
        docs = [
            [11, 12, 13, 14, 15],   # len 5
            [21, 22, 23],           # len 3
            [31, 32, 33, 34],       # len 4
            [41, 42, 43, 44],       # len 4
            [51, 52],               # len 2
            [],                     # empty doc should be ignored
        ]
        res = pack_sequences_best_fit(docs, max_seq_len=8, pad_token_id=99)
        # Total real tokens = 18 -> BFD packs (5+3=8), (4+4=8), (2+pad6=8) => 3 bins
        self.assertEqual(res["num_bins"], 3)
        self.assertGreater(res["packing_efficiency"], res["naive_pad_efficiency"] * 1.5)
        self.assertAlmostEqual(res["packing_efficiency"], 18.0 / 24.0, places=6)

        # Verify position_ids reset to 0 at every packed doc boundary and doc_ids=-1 on padding
        for b in range(res["num_bins"]):
            cu = res["cu_seqlens"][b]
            self.assertEqual(cu[0], 0)
            for k in range(len(cu) - 1):
                s, e = cu[k], cu[k + 1]
                expected_pos = torch.arange(e - s, dtype=torch.long)
                self.assertTrue(torch.equal(res["position_ids"][b, s:e], expected_pos))
                self.assertTrue(torch.all(res["doc_ids"][b, s:e] == k).item())
            if cu[-1] < 8:
                self.assertTrue(torch.all(res["doc_ids"][b, cu[-1] :] == -1).item())
                self.assertTrue(torch.all(res["input_ids"][b, cu[-1] :] == 99).item())

    def test_block_diagonal_mask_zero_cross_document_leakage(self):
        doc_ids = torch.tensor([[0, 0, 0, 1, 1, 1, -1, -1]])
        mask = build_block_diagonal_causal_mask(doc_ids)
        self.assertEqual(tuple(mask.shape), (1, 8, 8))
        # Doc 1 cannot attend to Doc 0
        self.assertFalse(mask[0, 3:6, 0:3].any().item())
        # Padding queries attend to nothing
        self.assertFalse(mask[0, 6:, :].any().item())
        # Within Doc 1 causal lower-triangle is strictly True
        expected_doc1 = torch.tril(torch.ones((3, 3), dtype=torch.bool))
        self.assertTrue(torch.equal(mask[0, 3:6, 3:6], expected_doc1))

        # End-to-end attention invariance check when perturbing Doc 0
        torch.manual_seed(0)
        q, k, v = torch.randn(1, 8, 12), torch.randn(1, 8, 12), torch.randn(1, 8, 12)
        scores1 = (q @ k.transpose(-1, -2)).masked_fill(~mask, float("-inf"))
        out1 = torch.nan_to_num(F.softmax(scores1, dim=-1), nan=0.0) @ v

        k_pert, v_pert = k.clone(), v.clone()
        k_pert[:, :3] += 100.0
        v_pert[:, :3] -= 50.0
        scores2 = (q @ k_pert.transpose(-1, -2)).masked_fill(~mask, float("-inf"))
        out2 = torch.nan_to_num(F.softmax(scores2, dim=-1), nan=0.0) @ v_pert
        self.assertAlmostEqual((out1[:, 3:6] - out2[:, 3:6]).abs().max().item(), 0.0, places=6)

    def test_ce_with_z_loss_penalizes_logit_drift_and_respects_ignore_index(self):
        torch.manual_seed(1)
        base_logits = torch.randn(2, 6, 32)
        targets = torch.randint(0, 32, (2, 6))
        targets[:, -2:] = -100  # Padding ignored

        low_logits = base_logits.clone().requires_grad_(True)
        drifted_logits = (base_logits + 30.0).clone().requires_grad_(True)

        r_low = compute_ce_with_z_loss(low_logits, targets, z_loss_weight=1e-3, ignore_index=-100)
        r_drift = compute_ce_with_z_loss(drifted_logits, targets, z_loss_weight=1e-3, ignore_index=-100)

        # CE is shift-invariant, but z-loss dramatically penalizes the +30 drift!
        self.assertAlmostEqual(r_low["ce_loss"].item(), r_drift["ce_loss"].item(), places=4)
        self.assertGreater(r_drift["z_loss"].item(), r_low["z_loss"].item() * 20.0)

        r_drift["total_loss"].backward()
        # Ignored positions receive exact zero gradient; valid positions receive positive downward push
        self.assertEqual(drifted_logits.grad[:, -2:].abs().max().item(), 0.0)
        self.assertGreater(drifted_logits.grad[:, :-2].sum().item(), 0.0)

    def test_causal_loss_spike_detector_isolates_corrupted_steps(self):
        losses = [3.0 - 0.01 * t for t in range(30)]
        grads = [0.8] * 30
        # Inject: (1) loss spike at t=15, (2) grad explosion at t=20, (3) NaN at t=24
        losses[15] = 12.0
        grads[20] = 18.0
        losses[24] = float("nan")

        res = detect_loss_spikes(
            losses, grads, ema_decay=0.85, spike_z_thresh=4.0, grad_norm_thresh=5.0, warmup_steps=8
        )
        self.assertEqual(res["spike_steps"], [15, 20, 24])
        self.assertTrue(res["rollback_recommended"])
        # Healthy EMA must remain finite and close to ~2.7–2.9 (unpolluted by 12.0 or NaN!)
        self.assertTrue(math.isfinite(res["healthy_ema_mean"]))
        self.assertLess(res["healthy_ema_mean"], 3.1)
        self.assertGreater(res["healthy_ema_mean"], 2.5)

    def test_chinchilla_closed_form_and_inference_aware_overtraining(self):
        # 5.76e23 FLOPs (near original Chinchilla scale ~70B / 1.4T)
        base = plan_chinchilla_compute(compute_flops=5.76e23, infer_tokens=0.0)
        self.assertAlmostEqual(6.0 * base["N_opt"] * base["D_opt"], 5.76e23, delta=5.76e17)
        self.assertGreater(base["tokens_per_param"], 15.0)
        self.assertLess(base["tokens_per_param"], 30.0)
        self.assertAlmostEqual(base["overtrain_ratio"], 1.0, places=6)

        # Adding massive inference demand (100T serving tokens) MUST shrink N and overtrain D!
        inf_plan = plan_chinchilla_compute(compute_flops=5.76e23, infer_tokens=1e14)
        self.assertLess(inf_plan["inference_opt_N"], base["N_opt"] * 0.7)
        self.assertGreater(inf_plan["inference_opt_D"], base["D_opt"] * 1.5)
        self.assertGreater(inf_plan["overtrain_ratio"], 2.0)

        # Verify equal quality (same predicted loss) with strictly lower total lifecycle FLOPs!
        loss_inf = (
            1.8172
            + 482.01 / (inf_plan["inference_opt_N"] ** 0.3478)
            + 2085.43 / (inf_plan["inference_opt_D"] ** 0.3658)
        )
        self.assertAlmostEqual(loss_inf, base["predicted_loss"], places=4)
        c_chinchilla_total = 6 * base["N_opt"] * base["D_opt"] + 2 * base["N_opt"] * 1e14
        c_overtrain_total = 6 * inf_plan["inference_opt_N"] * inf_plan["inference_opt_D"] + 2 * inf_plan["inference_opt_N"] * 1e14
        self.assertLess(c_overtrain_total, c_chinchilla_total)


if __name__ == "__main__":
    unittest.main()
