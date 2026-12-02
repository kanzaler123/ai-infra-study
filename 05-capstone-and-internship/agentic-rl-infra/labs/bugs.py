"""Stage 5 Fault-Injection Drills (`agentic-rl-infra`).

Demonstrates 3 catastrophic multi-turn Agentic RL bugs against `solution.py`:
  1. Leaking Observation tokens (`mask=1`) corrupts GRPO loss & explodes KL on tool errors.
  2. Off-by-one shift bug (`raw_mask[:-1]` instead of `raw_mask[1:]`) trains on `<obs>` start token
     while dropping the final assistant token!
  3. Naive `new_logp - ref_logp` KL estimator yields illegal negative KL values vs Schulman k3.
"""

from __future__ import annotations

from solution import (
    Segment,
    build_trajectory_loss_mask,
    compute_grpo_batch_loss,
    schulman_kl_approx,
)


def drill_1_observation_mask_leak() -> None:
    segs = [
        Segment("prompt", (1, 2)),
        Segment("assistant", (10, 11)),
        Segment("observation", (90, 91, 92)),
        Segment("assistant", (20,)),
    ]
    _, _, good_mask = build_trajectory_loss_mask(segs)
    # Bug: observation tokens erroneously marked 1!
    leaked_mask = [0, 1, 1, 1, 1, 1, 1]
    new_lp = [[-1.0, -0.8, -0.8, -8.0, -8.0, -8.0, -0.7], [-1.0, -1.2, -1.2, -8.0, -8.0, -8.0, -1.3]]
    old_lp = [[-1.0, -0.8, -0.8, -8.0, -8.0, -8.0, -0.7], [-1.0, -1.2, -1.2, -8.0, -8.0, -8.0, -1.3]]
    ref_lp = [[-1.0, -0.85, -0.85, -1.0, -1.0, -1.0, -0.75], [-1.0, -1.15, -1.15, -1.0, -1.0, -1.0, -1.25]]
    rewards = [1.0, 0.0]

    loss_good = compute_grpo_batch_loss(new_lp, old_lp, ref_lp, [good_mask, good_mask], rewards)
    loss_leaked = compute_grpo_batch_loss(new_lp, old_lp, ref_lp, [leaked_mask, leaked_mask], rewards)
    assert abs(loss_leaked - loss_good) > 10.0
    print(
        f"[BUG 1 REPRODUCED] Observation mask leak explodes loss: "
        f"clean_loss={loss_good:.4f} vs leaked_obs_loss={loss_leaked:.4f}"
    )


def drill_2_off_by_one_shift_bug() -> None:
    segs = [
        Segment("prompt", (1, 2)),
        Segment("assistant", (10, 11)),
        Segment("observation", (90, 91)),
    ]
    ids, raw_mask, good_shift = build_trajectory_loss_mask(segs)
    targets = ids[1:]  # [2, 10, 11, 90, 91]
    buggy_shift = raw_mask[:-1]  # Off-by-one! Forgot to left-shift!
    good_trained = [t for t, m in zip(targets, good_shift) if m == 1]
    buggy_trained = [t for t, m in zip(targets, buggy_shift) if m == 1]
    assert good_trained == [10, 11]
    assert 90 in buggy_trained and 10 not in buggy_trained
    print(
        f"[BUG 2 REPRODUCED] Off-by-one shift_mask (`raw[:-1]`): "
        f"trained targets={buggy_trained} (leaked obs token 90, dropped assistant token 10!) vs correct={good_trained}"
    )


def drill_3_negative_naive_kl() -> None:
    ref_lp, new_lp = -0.5, -1.2
    naive_kl = new_lp - ref_lp  # Negative!
    schulman_kl = schulman_kl_approx(ref_lp, new_lp)
    assert naive_kl < 0.0 and schulman_kl > 0.0
    print(
        f"[BUG 3 REPRODUCED] Naive KL (new-ref) = {naive_kl:.4f} (< 0 violates Gibbs inequality); "
        f"Schulman k3 KL = {schulman_kl:.4f} (>= 0)"
    )


if __name__ == "__main__":
    drill_1_observation_mask_leak()
    drill_2_off_by_one_shift_bug()
    drill_3_negative_naive_kl()
    print("All 3 Agentic RL GRPO fault-injection drills verified.")
