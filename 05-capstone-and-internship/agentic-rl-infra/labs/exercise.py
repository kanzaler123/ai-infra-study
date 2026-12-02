"""Stage 5 Lab (Exercise): Multi-Turn Agentic GRPO Core Engine & Observation Loss Masking.

Complete all TODO functions below so `test_correctness.py` passes!
Run:
    python scripts/run-labs.py --node agentic-rl-infra
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

VALID_ROLES = {"prompt", "assistant", "observation"}


@dataclass(frozen=True)
class Segment:
    """One contiguous role segment inside a multi-turn Agentic RL trajectory."""

    role: str  # "prompt" | "assistant" | "observation"
    tokens: tuple[int, ...]


def build_trajectory_loss_mask(
    segments: Sequence[Segment],
) -> tuple[list[int], list[int], list[int]]:
    """Pack multi-turn segments into `(input_ids, raw_mask, shift_mask)`.

    Requirements:
    - Validate every `seg.role` is in `VALID_ROLES`; raise `ValueError` otherwise.
    - Concatenate all tokens into `input_ids`.
    - Construct `raw_mask` of the same length as `input_ids`:
      - `1` ONLY for `role == "assistant"`
      - `0` STRICTLY for `role == "prompt"` and `role == "observation"`
    - Construct `shift_mask = raw_mask[1:]` (aligned with causal next-token targets
      `target_ids[t] = input_ids[t + 1]` predicted by `logits[t]`).
      For empty or 1-token sequences, `shift_mask` is `[]`.
    - Return `(input_ids, raw_mask, shift_mask)`.
    """
    raise NotImplementedError("TODO: implement multi-turn build_trajectory_loss_mask")


def compute_group_advantages(rewards: Sequence[float], eps: float = 1e-8) -> list[float]:
    """Compute GRPO group-relative normalized advantages: `(r_i - mean) / (std + eps)`.

    Requirements:
    - Raise `ValueError` if `rewards` is empty.
    - Use population standard deviation `sqrt(mean((r_i - mean)^2))`.
    - If `std == 0.0` (all group rewards identical), return `[0.0] * len(rewards)` cleanly.
    """
    raise NotImplementedError("TODO: implement GRPO compute_group_advantages")


def schulman_kl_approx(ref_logp: float, new_logp: float) -> float:
    """Unbiased non-negative Schulman k3 KL estimator: `exp(ref - new) - (ref - new) - 1`.

    Always satisfies `kl >= 0.0` and equals `0.0` when `new_logp == ref_logp`.
    """
    raise NotImplementedError("TODO: implement Schulman non-negative KL approximation")


def grpo_token_objective(
    new_logp: float,
    old_logp: float,
    ref_logp: float,
    advantage: float,
    clip_eps: float = 0.2,
    kl_beta: float = 0.02,
) -> float:
    """Compute per-token GRPO objective (to be MAXIMIZED; loss is its negation):

        ratio = exp(new_logp - old_logp)
        clipped = min(max(ratio, 1 - clip_eps), 1 + clip_eps)
        surrogate = min(ratio * advantage, clipped * advantage)
        return surrogate - kl_beta * schulman_kl_approx(ref_logp, new_logp)
    """
    raise NotImplementedError("TODO: implement clipped GRPO token surrogate + KL")


def compute_grpo_batch_loss(
    trajectories_new_lp: Sequence[Sequence[float]],
    trajectories_old_lp: Sequence[Sequence[float]],
    trajectories_ref_lp: Sequence[Sequence[float]],
    shift_masks: Sequence[Sequence[int]],
    rewards: Sequence[float],
    clip_eps: float = 0.2,
    kl_beta: float = 0.02,
) -> float:
    """Compute masked batch GRPO loss over a group of G multi-turn trajectories.

    Requirements:
    - Validate all 5 outer sequences have the same non-zero length `G`.
    - Compute group advantages via `compute_group_advantages(rewards)`.
    - For each trajectory `i` and next-token position `t`:
      - Validate `len(new_lp) == len(old_lp) == len(ref_lp) == len(shift_mask)`.
      - Strictly skip / zero out any position where `shift_masks[i][t] == 0`
        (so even arbitrary extreme values at observation positions CANNOT leak into loss!).
      - Accumulate `obj_sum += grpo_token_objective(...)` and `active_count += 1`
        only when `shift_masks[i][t] == 1`.
    - Return `-obj_sum / max(active_count, 1)`.
    """
    raise NotImplementedError("TODO: implement masked compute_grpo_batch_loss")
