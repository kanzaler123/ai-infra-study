"""Stage 5 Lab (Solution): Multi-Turn Agentic GRPO Core Engine & Observation Loss Masking."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

VALID_ROLES = {"prompt", "assistant", "observation"}


@dataclass(frozen=True)
class Segment:
    """One contiguous role segment inside a multi-turn Agentic RL trajectory."""

    role: str
    tokens: tuple[int, ...]


def build_trajectory_loss_mask(
    segments: Sequence[Segment],
) -> tuple[list[int], list[int], list[int]]:
    input_ids: list[int] = []
    raw_mask: list[int] = []
    for seg in segments:
        if seg.role not in VALID_ROLES:
            raise ValueError(f"Unknown segment role: {seg.role!r}")
        mask_val = 1 if seg.role == "assistant" else 0
        for tok in seg.tokens:
            input_ids.append(tok)
            raw_mask.append(mask_val)
    shift_mask = raw_mask[1:] if len(raw_mask) > 1 else []
    return input_ids, raw_mask, shift_mask


def compute_group_advantages(rewards: Sequence[float], eps: float = 1e-8) -> list[float]:
    if not rewards:
        raise ValueError("rewards must be non-empty")
    n = len(rewards)
    mean_r = sum(rewards) / n
    var_r = sum((r - mean_r) ** 2 for r in rewards) / n
    std_r = math.sqrt(var_r)
    if std_r == 0.0:
        return [0.0] * n
    return [(r - mean_r) / (std_r + eps) for r in rewards]


def schulman_kl_approx(ref_logp: float, new_logp: float) -> float:
    delta = ref_logp - new_logp
    return math.exp(delta) - delta - 1.0


def grpo_token_objective(
    new_logp: float,
    old_logp: float,
    ref_logp: float,
    advantage: float,
    clip_eps: float = 0.2,
    kl_beta: float = 0.02,
) -> float:
    ratio = math.exp(new_logp - old_logp)
    clipped = min(max(ratio, 1.0 - clip_eps), 1.0 + clip_eps)
    surrogate = min(ratio * advantage, clipped * advantage)
    kl = schulman_kl_approx(ref_logp, new_logp)
    return surrogate - kl_beta * kl


def compute_grpo_batch_loss(
    trajectories_new_lp: Sequence[Sequence[float]],
    trajectories_old_lp: Sequence[Sequence[float]],
    trajectories_ref_lp: Sequence[Sequence[float]],
    shift_masks: Sequence[Sequence[int]],
    rewards: Sequence[float],
    clip_eps: float = 0.2,
    kl_beta: float = 0.02,
) -> float:
    g = len(rewards)
    if g == 0 or not (
        len(trajectories_new_lp) == len(trajectories_old_lp) == len(trajectories_ref_lp) == len(shift_masks) == g
    ):
        raise ValueError("All trajectory batch inputs must have identical non-zero length G")

    advantages = compute_group_advantages(rewards)
    obj_sum = 0.0
    active_count = 0

    for i in range(g):
        new_seq = trajectories_new_lp[i]
        old_seq = trajectories_old_lp[i]
        ref_seq = trajectories_ref_lp[i]
        mask_seq = shift_masks[i]
        if not (len(new_seq) == len(old_seq) == len(ref_seq) == len(mask_seq)):
            raise ValueError(f"Sequence length mismatch in trajectory {i}")
        adv = advantages[i]
        for n_lp, o_lp, r_lp, m in zip(new_seq, old_seq, ref_seq, mask_seq):
            if m == 0:
                continue
            obj_sum += grpo_token_objective(
                n_lp, o_lp, r_lp, adv, clip_eps=clip_eps, kl_beta=kl_beta
            )
            active_count += 1

    return -obj_sum / max(active_count, 1)
