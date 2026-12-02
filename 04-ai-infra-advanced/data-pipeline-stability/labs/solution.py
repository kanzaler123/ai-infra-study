"""Stage 4 Lab (Reference Solution): Sequence Packing, Block-Diagonal Mask, z-loss/Spike Detection & Chinchilla Planner."""

from __future__ import annotations

import math

import torch
import torch.nn.functional as F


def pack_sequences_best_fit(
    docs: list[list[int]],
    *,
    max_seq_len: int,
    pad_token_id: int = 0,
) -> dict:
    clean_docs = [list(d[:max_seq_len]) for d in docs if len(d) > 0]
    if not clean_docs:
        raise ValueError("docs must contain at least one non-empty sequence")

    sorted_docs = sorted(clean_docs, key=len, reverse=True)
    bins: list[list[list[int]]] = []
    bin_rem: list[int] = []

    for doc in sorted_docs:
        doc_len = len(doc)
        best_idx = -1
        best_rem = max_seq_len + 1
        for idx, rem in enumerate(bin_rem):
            if rem >= doc_len and rem < best_rem:
                best_rem = rem
                best_idx = idx
        if best_idx >= 0:
            bins[best_idx].append(doc)
            bin_rem[best_idx] -= doc_len
        else:
            bins.append([doc])
            bin_rem.append(max_seq_len - doc_len)

    num_bins = len(bins)
    input_ids = torch.full((num_bins, max_seq_len), pad_token_id, dtype=torch.long)
    doc_ids = torch.full((num_bins, max_seq_len), -1, dtype=torch.long)
    position_ids = torch.zeros((num_bins, max_seq_len), dtype=torch.long)
    cu_seqlens: list[list[int]] = []

    total_real_tokens = 0
    for b_idx, bin_docs in enumerate(bins):
        offset = 0
        cu = [0]
        for local_doc_id, doc in enumerate(bin_docs):
            dlen = len(doc)
            input_ids[b_idx, offset : offset + dlen] = torch.tensor(doc, dtype=torch.long)
            doc_ids[b_idx, offset : offset + dlen] = local_doc_id
            position_ids[b_idx, offset : offset + dlen] = torch.arange(dlen, dtype=torch.long)
            offset += dlen
            cu.append(offset)
            total_real_tokens += dlen
        cu_seqlens.append(cu)

    return {
        "input_ids": input_ids,
        "doc_ids": doc_ids,
        "position_ids": position_ids,
        "cu_seqlens": cu_seqlens,
        "num_bins": num_bins,
        "packing_efficiency": total_real_tokens / float(num_bins * max_seq_len),
        "naive_pad_efficiency": total_real_tokens / float(len(clean_docs) * max_seq_len),
    }


def build_block_diagonal_causal_mask(doc_ids: torch.Tensor) -> torch.Tensor:
    seq_len = doc_ids.shape[-1]
    idx = torch.arange(seq_len, device=doc_ids.device)
    causal = idx[None, :] <= idx[:, None]
    same_doc = doc_ids.unsqueeze(-1) == doc_ids.unsqueeze(-2)
    valid_q = doc_ids.unsqueeze(-1) >= 0
    return causal & same_doc & valid_q


def compute_ce_with_z_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    *,
    z_loss_weight: float = 1e-4,
    ignore_index: int = -100,
) -> dict:
    vocab_size = logits.shape[-1]
    flat_logits = logits.reshape(-1, vocab_size)
    flat_targets = targets.reshape(-1)
    valid = flat_targets != ignore_index
    if not valid.any():
        raise ValueError("No valid (non-ignored) targets present")

    ce_loss = F.cross_entropy(flat_logits, flat_targets, ignore_index=ignore_index)
    log_z = torch.logsumexp(flat_logits[valid], dim=-1)
    z_loss = z_loss_weight * (log_z**2).mean()
    total_loss = ce_loss + z_loss
    return {
        "total_loss": total_loss,
        "ce_loss": ce_loss,
        "z_loss": z_loss,
        "mean_log_z": log_z.mean(),
    }


def detect_loss_spikes(
    losses: list[float],
    grad_norms: list[float],
    *,
    ema_decay: float = 0.9,
    spike_z_thresh: float = 4.0,
    grad_norm_thresh: float = 5.0,
    warmup_steps: int = 10,
) -> dict:
    if len(losses) != len(grad_norms):
        raise ValueError("losses and grad_norms must have equal length")

    spike_steps: list[int] = []
    ema_mean: float | None = None
    ema_var: float = 1e-4

    for t, (loss, gn) in enumerate(zip(losses, grad_norms)):
        finite = math.isfinite(loss) and math.isfinite(gn)
        if not finite:
            spike_steps.append(t)
            continue

        if ema_mean is None:
            ema_mean = float(loss)
            ema_var = 1e-4
            continue

        is_spike = False
        if t >= warmup_steps:
            std = math.sqrt(max(ema_var, 1e-8))
            if (loss - ema_mean) > spike_z_thresh * std or gn > grad_norm_thresh:
                is_spike = True

        if is_spike:
            spike_steps.append(t)
        else:
            diff = loss - ema_mean
            ema_mean = ema_decay * ema_mean + (1.0 - ema_decay) * loss
            ema_var = ema_decay * ema_var + (1.0 - ema_decay) * (diff * diff)

    return {
        "spike_steps": spike_steps,
        "healthy_ema_mean": float(ema_mean if ema_mean is not None else float("nan")),
        "rollback_recommended": len(spike_steps) > 0,
    }


def plan_chinchilla_compute(
    compute_flops: float,
    *,
    infer_tokens: float = 0.0,
    E: float = 1.8172,
    A: float = 482.01,
    B: float = 2085.43,
    alpha: float = 0.3478,
    beta: float = 0.3658,
) -> dict:
    G = ((alpha * A) / (beta * B)) ** (1.0 / (alpha + beta))
    a_exp = beta / (alpha + beta)
    b_exp = alpha / (alpha + beta)

    n_opt = G * ((compute_flops / 6.0) ** a_exp)
    d_opt = (1.0 / G) * ((compute_flops / 6.0) ** b_exp)
    pred_loss = E + A / (n_opt**alpha) + B / (d_opt**beta)

    if infer_tokens <= 0.0:
        inf_n, inf_d, overtrain = n_opt, d_opt, 1.0
    else:
        # Minimum feasible N where A / N^alpha < pred_loss - E
        n_min_asymp = (A / (pred_loss - E)) ** (1.0 / alpha)
        lo = math.log(n_min_asymp * 1.005)
        hi = math.log(n_opt)

        def total_cost(log_n: float) -> float:
            n = math.exp(log_n)
            rem = pred_loss - E - A / (n**alpha)
            if rem <= 1e-12:
                return float("inf")
            d = (B / rem) ** (1.0 / beta)
            return 6.0 * n * d + 2.0 * n * infer_tokens

        # Golden-section search on strictly unimodal log-N objective
        phi = (math.sqrt(5.0) - 1.0) / 2.0
        for _ in range(80):
            m1 = hi - phi * (hi - lo)
            m2 = lo + phi * (hi - lo)
            if total_cost(m1) < total_cost(m2):
                hi = m2
            else:
                lo = m1
        inf_n = math.exp(0.5 * (lo + hi))
        inf_d = (B / (pred_loss - E - A / (inf_n**alpha))) ** (1.0 / beta)
        overtrain = (inf_d / inf_n) / (d_opt / n_opt)

    return {
        "N_opt": n_opt,
        "D_opt": d_opt,
        "tokens_per_param": d_opt / n_opt,
        "predicted_loss": pred_loss,
        "inference_opt_N": inf_n,
        "inference_opt_D": inf_d,
        "overtrain_ratio": overtrain,
    }
