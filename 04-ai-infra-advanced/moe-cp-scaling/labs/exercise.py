"""Stage 4 Lab (Kata Exercise): ZigZag Ring Attention, Aux-Free MoE Balancing & MoE Decode Bandwidth Model.

运行验证：
  python scripts/run-labs.py --node moe-cp-scaling --mode exercise
核对参考答案：
  python scripts/run-labs.py --node moe-cp-scaling --mode solution
"""

from __future__ import annotations

import math
import torch


def simulate_ring_attention_cp(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    *,
    cp_size: int = 4,
    zigzag: bool = True,
) -> tuple[torch.Tensor, list[int], float]:
    """Simulate Causal Ring Attention across `cp_size` ranks with Contiguous vs ZigZag partitioning.

    Requirements:
      - `q, k, v` have shape `[B, H, N, D]`.
      - When `zigzag=True`: partition sequence into `2 * cp_size` chunks and pair symmetric chunks
        `{r, 2*cp_size - 1 - r}` for rank `r` -> achieves 1.0x causal load balance!
      - When `zigzag=False`: contiguous slice `r` -> severe causal imbalance (~7x for cp_size=4).
      - Perform Online Softmax over all KV blocks (skipping fully upper-triangular masked blocks),
        count valid unmasked `(q_pos >= k_pos)` attention pairs per rank in `work_per_rank`.
      - Return `(output, work_per_rank, max(work_per_rank) / min(work_per_rank))`.
    """
    # TODO(Kata): 实现 Contiguous vs ZigZag Ring Attention (Online Softmax + Causal 跳过 + 每卡计算量统计)
    raise NotImplementedError("TODO(Kata): implement simulate_ring_attention_cp")


def aux_free_router_balance(
    logits_steps: list[torch.Tensor],
    *,
    top_k: int,
    gamma: float = 0.02,
    use_aux_free: bool = True,
) -> dict:
    """DeepSeek-V3 Auxiliary-Loss-Free dynamic bias router balancer.

    At each step:
      - Compute `scores = torch.sigmoid(logits.float())`.
      - Pick Top-K experts using `scores + bias` (if `use_aux_free`) else `scores`.
      - Count tokens routed to each expert, compute `max_to_avg = counts.max() / avg_load`.
      - If `use_aux_free`: update `bias = bias - gamma * torch.sign(counts - avg_load)`.
    Return dict: {"initial_max_to_avg", "final_max_to_avg", "history", "final_bias", "last_counts"}.
    """
    # TODO(Kata): 实现 DeepSeek-V3 无辅助损失动态偏置路由均衡循环并记录初始/末尾 Max/Avg 负载比
    raise NotImplementedError("TODO(Kata): implement aux_free_router_balance")


def moe_decode_expert_batch_model(
    *,
    b_global: int,
    num_experts: int,
    top_k: int,
    expert_weight_bytes: int,
    hbm_bw_bytes_s: float,
) -> dict:
    """Analytical MoE Decode batch dilution & coupon-collector expert activation bandwidth model.

    Formulas:
      - `b_expert_expected = b_global * top_k / num_experts`
      - `prob_expert_active = 1 - (1 - top_k / num_experts) ** b_global`
      - `expected_active_experts = num_experts * prob_expert_active`
      - `total_weight_bytes_read = expected_active_experts * expert_weight_bytes`
      - `weight_read_ms = (total_weight_bytes_read / hbm_bw_bytes_s) * 1e3`
    """
    # TODO(Kata): 实现 MoE Decode 单专家有效 Batch 稀释公式与优惠券收集者 HBM 权重读取模型
    raise NotImplementedError("TODO(Kata): implement moe_decode_expert_batch_model")
