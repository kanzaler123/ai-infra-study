import importlib
import math
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
Segment = TARGET.Segment
build_trajectory_loss_mask = TARGET.build_trajectory_loss_mask
compute_group_advantages = TARGET.compute_group_advantages
schulman_kl_approx = TARGET.schulman_kl_approx
grpo_token_objective = TARGET.grpo_token_objective
compute_grpo_batch_loss = TARGET.compute_grpo_batch_loss


class TestAgenticRLGRPO(unittest.TestCase):
    def test_multi_turn_mask_and_next_token_shift_alignment(self):
        segs = [
            Segment("prompt", (1, 2, 3)),
            Segment("assistant", (10, 11)),
            Segment("observation", (90, 91, 92)),
            Segment("assistant", (20, 21)),
        ]
        ids, raw_mask, shift_mask = build_trajectory_loss_mask(segs)
        self.assertEqual(ids, [1, 2, 3, 10, 11, 90, 91, 92, 20, 21])
        self.assertEqual(raw_mask, [0, 0, 0, 1, 1, 0, 0, 0, 1, 1])
        # Target sequence is ids[1:] = [2, 3, 10, 11, 90, 91, 92, 20, 21]
        # Only predictions whose target is an assistant token (10, 11, 20, 21) have mask == 1!
        self.assertEqual(shift_mask, [0, 0, 1, 1, 0, 0, 0, 1, 1])
        targets = ids[1:]
        active_targets = [tok for tok, m in zip(targets, shift_mask) if m == 1]
        self.assertEqual(active_targets, [10, 11, 20, 21])

    def test_invalid_role_raises_value_error(self):
        with self.assertRaises(ValueError):
            build_trajectory_loss_mask([Segment("system_hack", (1, 2))])

    def test_group_advantages_zero_mean_and_identical_reward_safety(self):
        adv = compute_group_advantages([1.0, 0.0, 1.0, 0.0])
        self.assertAlmostEqual(sum(adv), 0.0, places=7)
        self.assertAlmostEqual(adv[0], 1.0, places=5)
        self.assertAlmostEqual(adv[1], -1.0, places=5)
        # All identical rewards must not produce NaN or divide-by-zero
        flat = compute_group_advantages([0.5, 0.5, 0.5, 0.5])
        self.assertEqual(flat, [0.0, 0.0, 0.0, 0.0])

    def test_schulman_kl_strictly_non_negative(self):
        self.assertAlmostEqual(schulman_kl_approx(-1.5, -1.5), 0.0, places=12)
        for delta in (-2.0, -0.5, -0.01, 0.01, 0.5, 2.0):
            kl = schulman_kl_approx(-1.0 + delta, -1.0)
            self.assertGreater(kl, 0.0)

    def test_grpo_clipping_positive_and_negative_advantages(self):
        # Positive advantage, ratio = exp(0.5) ~ 1.6487 > 1.2 -> clipped at 1.2 * A
        obj_pos = grpo_token_objective(-0.5, -1.0, -0.5, advantage=2.0, clip_eps=0.2, kl_beta=0.0)
        self.assertAlmostEqual(obj_pos, 1.2 * 2.0, places=7)
        # Negative advantage, ratio = exp(-0.5) ~ 0.6065 < 0.8 -> min(ratio*A, 0.8*A) = 0.8 * A
        obj_neg = grpo_token_objective(-1.5, -1.0, -1.5, advantage=-2.0, clip_eps=0.2, kl_beta=0.0)
        self.assertAlmostEqual(obj_neg, 0.8 * (-2.0), places=7)

    def test_batch_loss_completely_immune_to_observation_perturbations(self):
        segs = [
            Segment("prompt", (1, 2)),
            Segment("assistant", (10, 11)),
            Segment("observation", (90, 91)),
            Segment("assistant", (20,)),
        ]
        _, _, smask = build_trajectory_loss_mask(segs)
        # len(smask) = 6; indices 0(prompt), 3(obs), 4(obs) are masked out (0)
        new_a = [[-1.0, -0.8, -0.9, -2.0, -2.0, -0.7], [-1.0, -1.2, -1.1, -2.0, -2.0, -1.3]]
        old_lp = [[-1.0, -0.9, -0.9, -2.0, -2.0, -0.8], [-1.0, -1.1, -1.1, -2.0, -2.0, -1.2]]
        ref_lp = [[-1.0, -0.95, -0.95, -2.0, -2.0, -0.85], [-1.0, -1.05, -1.05, -2.0, -2.0, -1.15]]
        rewards = [1.0, 0.0]

        loss_clean = compute_grpo_batch_loss(new_a, old_lp, ref_lp, [smask, smask], rewards)
        # Inject extreme logp perturbations ONLY on masked-out observation positions (3 and 4)
        new_perturbed = [list(row) for row in new_a]
        new_perturbed[0][3] = -50.0
        new_perturbed[0][4] = -40.0
        new_perturbed[1][3] = -60.0
        loss_perturbed = compute_grpo_batch_loss(new_perturbed, old_lp, ref_lp, [smask, smask], rewards)
        self.assertAlmostEqual(loss_clean, loss_perturbed, places=12)
        self.assertTrue(math.isfinite(loss_clean))


if __name__ == "__main__":
    unittest.main()
