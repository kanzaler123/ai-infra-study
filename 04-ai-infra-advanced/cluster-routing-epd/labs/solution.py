"""Stage 4 Lab (Reference Solution): Bounded-Load Prefix-Aware Routing, Multi-LoRA Batched SGMV & Multimodal EPD Sizing."""

from __future__ import annotations

import math

import torch


def _longest_common_prefix(a: list[int], b: list[int]) -> int:
    limit = min(len(a), len(b))
    i = 0
    while i < limit and a[i] == b[i]:
        i += 1
    return i


def route_prefix_aware_bounded(
    request_tokens: list[int],
    workers: list[dict],
    *,
    alpha: float = 0.7,
    max_load_ratio: float = 0.85,
) -> dict:
    if not workers:
        raise ValueError("workers list must not be empty")

    req_len = len(request_tokens)
    evaluated: list[dict] = []
    for w in workers:
        wid = str(w["worker_id"])
        cap = float(w["capacity"])
        if cap <= 0:
            raise ValueError(f"Worker {wid} capacity must be positive")
        load_ratio = float(w["active_load"]) / cap
        best_match = 0
        for pref in w.get("cached_prefixes", []):
            m = _longest_common_prefix(request_tokens, pref)
            if m > best_match:
                best_match = m
        match_ratio = (best_match / float(req_len)) if req_len > 0 else 0.0
        cost = alpha * (1.0 - match_ratio) + (1.0 - alpha) * load_ratio
        evaluated.append({
            "worker_id": wid,
            "matched_tokens": best_match,
            "match_ratio": match_ratio,
            "load_ratio": load_ratio,
            "cost": cost,
        })

    healthy = [e for e in evaluated if e["load_ratio"] < max_load_ratio]
    overloaded_fallback = len(healthy) == 0
    pool = evaluated if overloaded_fallback else healthy

    chosen = min(pool, key=lambda e: (e["cost"], e["load_ratio"], e["worker_id"]))
    return {
        "worker_id": chosen["worker_id"],
        "matched_tokens": chosen["matched_tokens"],
        "match_ratio": chosen["match_ratio"],
        "load_ratio": chosen["load_ratio"],
        "overloaded_fallback": overloaded_fallback,
        "cost": chosen["cost"],
    }


def batched_multi_lora_forward(
    x: torch.Tensor,
    base_weight: torch.Tensor,
    adapter_ids: list[str | None],
    adapters: dict[str, dict],
) -> torch.Tensor:
    if x.shape[0] != len(adapter_ids):
        raise ValueError(f"Batch size {x.shape[0]} != len(adapter_ids) {len(adapter_ids)}")

    # 1. Single shared base GEMM across the entire heterogeneous batch
    out = x @ base_weight.T

    # 2. Grouped segmented low-rank updates (Punica SGMV semantics)
    groups: dict[str, list[int]] = {}
    for i, aid in enumerate(adapter_ids):
        if aid is not None:
            if aid not in adapters:
                raise KeyError(f"Unknown adapter_id: {aid!r}")
            groups.setdefault(aid, []).append(i)

    if not groups:
        return out

    delta_full = torch.zeros_like(out)
    for aid, idxs in groups.items():
        ad = adapters[aid]
        idx_t = torch.tensor(idxs, dtype=torch.long, device=x.device)
        x_sub = x.index_select(0, idx_t)
        a_mat = ad["A"]
        b_mat = ad["B"]
        scaling = float(ad["scaling"])
        delta = scaling * ((x_sub @ a_mat.T) @ b_mat.T)
        delta_full.index_add_(0, idx_t, delta)

    return out + delta_full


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
    total_prefill_tokens = float(avg_text_tokens) + float(avg_images_per_req) * float(tokens_per_image)

    n_encode = (
        0
        if avg_images_per_req <= 0
        else math.ceil((req_per_sec * avg_images_per_req) / (target_util * e_img_per_sec))
    )
    n_prefill = (
        0
        if total_prefill_tokens <= 0
        else math.ceil((req_per_sec * total_prefill_tokens) / (target_util * p_tok_per_sec))
    )
    n_decode = (
        0
        if avg_output_tokens <= 0
        else math.ceil((req_per_sec * avg_output_tokens) / (target_util * d_tok_per_sec))
    )

    epd_hourly_cost = (
        n_encode * float(e_cost_per_hr)
        + n_prefill * float(p_cost_per_hr)
        + n_decode * float(d_cost_per_hr)
    )

    gpu_sec_per_req = (
        (avg_images_per_req / e_img_per_sec if avg_images_per_req > 0 else 0.0)
        + (total_prefill_tokens / p_tok_per_sec if total_prefill_tokens > 0 else 0.0)
        + (avg_output_tokens / d_tok_per_sec if avg_output_tokens > 0 else 0.0)
    )
    colocated_replicas = math.ceil((req_per_sec * gpu_sec_per_req) / target_util) if req_per_sec > 0 else 0
    colocated_hourly_cost = colocated_replicas * float(p_cost_per_hr)
    cost_saving_ratio = (
        (colocated_hourly_cost - epd_hourly_cost) / colocated_hourly_cost
        if colocated_hourly_cost > 0
        else 0.0
    )

    return {
        "n_encode": n_encode,
        "n_prefill": n_prefill,
        "n_decode": n_decode,
        "total_prefill_tokens_per_req": total_prefill_tokens,
        "epd_hourly_cost": epd_hourly_cost,
        "colocated_replicas": colocated_replicas,
        "colocated_hourly_cost": colocated_hourly_cost,
        "cost_saving_ratio": cost_saving_ratio,
    }
