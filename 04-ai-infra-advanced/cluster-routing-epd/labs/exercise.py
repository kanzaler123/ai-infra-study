"""Stage 4 Lab (Kata Exercise): Bounded-Load Prefix-Aware Routing, Multi-LoRA Batched SGMV & Multimodal EPD Sizing.

运行验证：
  python scripts/run-labs.py --node cluster-routing-epd --mode exercise
核对参考答案：
  python scripts/run-labs.py --node cluster-routing-epd --mode solution
"""

from __future__ import annotations

import torch


def route_prefix_aware_bounded(
    request_tokens: list[int],
    workers: list[dict],
    *,
    alpha: float = 0.7,
    max_load_ratio: float = 0.85,
) -> dict:
    """Route a request across inference workers using Bounded-Load Prefix-Aware scoring (Dynamo / llm-d style).

    Each worker in `workers` has:
      {"worker_id": str, "cached_prefixes": list[list[int]], "active_load": float, "capacity": float}

    Rules:
      1. For each worker, compute `matched_tokens` = longest contiguous common prefix length starting
         at index 0 between `request_tokens` and any sequence in `cached_prefixes`.
         `match_ratio = matched_tokens / len(request_tokens)` (0.0 if `request_tokens` is empty).
         `load_ratio = active_load / capacity`.
      2. Bounded-Load Filter: prefer workers with `load_ratio < max_load_ratio`.
         If NO worker satisfies `load_ratio < max_load_ratio` (cluster saturated), set
         `overloaded_fallback = True` and fall back to evaluating all workers.
      3. Within the candidate pool, choose the worker minimizing:
         `cost = alpha * (1.0 - match_ratio) + (1.0 - alpha) * load_ratio`
         (tie-break by lower `load_ratio`, then lexicographical `worker_id`).

    Return dict:
      "worker_id", "matched_tokens", "match_ratio", "load_ratio", "overloaded_fallback", "cost".
    """
    # TODO(Kata): 实现带硬负载水位防雪崩保护的 Bounded-Load Prefix-Aware 集群路由器
    raise NotImplementedError("TODO(Kata): implement route_prefix_aware_bounded")


def batched_multi_lora_forward(
    x: torch.Tensor,
    base_weight: torch.Tensor,
    adapter_ids: list[str | None],
    adapters: dict[str, dict],
) -> torch.Tensor:
    """Compute a mixed-tenant Multi-LoRA batch using 1 shared base GEMM + grouped heterogeneous-rank updates.

    - `x`: `[B, d_in]`, `base_weight`: `[d_out, d_in]`.
    - `adapter_ids`: length `B` list where each entry is either an adapter key in `adapters` or `None` (base-only).
    - `adapters[aid]`: `{"A": Tensor[r, d_in], "B": Tensor[d_out, r], "scaling": float}` (ranks `r` may vary across adapters!).
    - Compute shared base projection `out = x @ base_weight.T` once for the full batch.
    - Group batch rows by `adapter_id` (skipping `None`) and add `scaling * ((x[idx] @ A.T) @ B.T)` per adapter group.
    Return `[B, d_out]` output tensor.
    """
    # TODO(Kata): 实现共享基座一次 GEMM + 按适配器分组的异构秩 Multi-LoRA 前向计算
    raise NotImplementedError("TODO(Kata): implement batched_multi_lora_forward")


def plan_epd_cluster_sizing(
    *,
    req_per_sec: float,
    avg_images_per_req: float,
    avg_text_tokens: float,
    tokens_per_image: int,
    avg_output_tokens: float,
    e_img_per_sec: float,
    p_tok_per_sec: float,
    d_tok_per_sec: float,
    e_cost_per_hr: float,
    p_cost_per_hr: float,
    d_cost_per_hr: float,
    target_util: float = 0.8,
) -> dict:
    """Size independent Encode (E), Prefill (P), and Decode (D) replica pools and compare hourly cost vs colocated baseline.

    Formulas:
      - `total_prefill_tokens_per_req = avg_text_tokens + avg_images_per_req * tokens_per_image`
      - `n_encode = 0` if `avg_images_per_req <= 0` else `ceil((req_per_sec * avg_images_per_req) / (target_util * e_img_per_sec))`
      - `n_prefill = ceil((req_per_sec * total_prefill_tokens_per_req) / (target_util * p_tok_per_sec))`
      - `n_decode = ceil((req_per_sec * avg_output_tokens) / (target_util * d_tok_per_sec))`
      - `epd_hourly_cost = n_encode * e_cost_per_hr + n_prefill * p_cost_per_hr + n_decode * d_cost_per_hr`
      - Monolithic colocated baseline (all 3 stages share expensive `p_cost_per_hr` GPUs):
        `colocated_replicas = ceil(req_per_sec * (avg_images_per_req / e_img_per_sec + total_prefill_tokens_per_req / p_tok_per_sec + avg_output_tokens / d_tok_per_sec) / target_util)`
        `colocated_hourly_cost = colocated_replicas * p_cost_per_hr`
      - `cost_saving_ratio = (colocated_hourly_cost - epd_hourly_cost) / colocated_hourly_cost` (0.0 if colocated_hourly_cost == 0).

    Return dict:
      "n_encode", "n_prefill", "n_decode", "total_prefill_tokens_per_req",
      "epd_hourly_cost", "colocated_replicas", "colocated_hourly_cost", "cost_saving_ratio".
    """
    # TODO(Kata): 实现多模态 EPD 三阶段独立扩缩容副本与小时成本核算规划器
    raise NotImplementedError("TODO(Kata): implement plan_epd_cluster_sizing")
