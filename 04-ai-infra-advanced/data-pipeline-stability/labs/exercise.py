"""Stage 4 Lab (Kata Exercise): Sequence Packing, Block-Diagonal Mask, z-loss/Spike Detection & Chinchilla Planner.

运行验证：
  python scripts/run-labs.py --node data-pipeline-stability --mode exercise
核对参考答案：
  python scripts/run-labs.py --node data-pipeline-stability --mode solution
"""

from __future__ import annotations

import torch


def pack_sequences_best_fit(
    docs: list[list[int]],
    *,
    max_seq_len: int,
    pad_token_id: int = 0,
) -> dict:
    """Pack variable-length token documents into fixed-length bins via Best-Fit Decreasing (BFD).

    Rules:
      - Ignore empty docs; truncate any doc longer than `max_seq_len` to `max_seq_len`.
      - Sort documents by length descending (BFD).
      - For each doc, place it into the existing bin with the smallest remaining capacity >= len(doc);
        if none fits, open a new bin of capacity `max_seq_len`.
      - Construct per-bin tensors of shape `[num_bins, max_seq_len]` (dtype `torch.long`):
          * `input_ids`: concatenated doc tokens, right-padded with `pad_token_id`.
          * `doc_ids`: local doc index `0, 1, 2, ...` inside each bin; `-1` on padding positions.
          * `position_ids`: resets to `0, 1, ..., len(doc)-1` for every packed doc; `0` on padding.
      - `cu_seqlens`: list of cumulative sequence-length lists per bin, e.g. `[0, len(d0), len(d0)+len(d1), ...]`.
      - `packing_efficiency`: `total_real_tokens / (num_bins * max_seq_len)`.
      - `naive_pad_efficiency`: `total_real_tokens / (num_valid_docs * max_seq_len)`.

    Return dict with keys:
      "input_ids", "doc_ids", "position_ids", "cu_seqlens", "num_bins",
      "packing_efficiency", "naive_pad_efficiency".
    """
    # TODO(Kata): 实现 Best-Fit Decreasing 序列拼箱、按文档重置 position_ids 与 cu_seqlens 生成
    raise NotImplementedError("TODO(Kata): implement pack_sequences_best_fit")


def build_block_diagonal_causal_mask(doc_ids: torch.Tensor) -> torch.Tensor:
    """Build boolean block-diagonal causal attention mask supporting `[L]` or `[B, L]` doc_ids.

    Position `i` may attend to position `j` iff:
      1) `j <= i` (causal),
      2) `doc_ids[..., i] == doc_ids[..., j]` (same document — zero cross-doc leakage), AND
      3) `doc_ids[..., i] >= 0` (exclude padding tokens marked as -1).

    Return bool tensor of shape `[L, L]` (for 1D input) or `[B, L, L]` (for 2D input).
    """
    # TODO(Kata): 构造支持 [L] 与 [B, L] 的跨文档块对角因果布尔掩码
    raise NotImplementedError("TODO(Kata): implement build_block_diagonal_causal_mask")


def compute_ce_with_z_loss(
    logits: torch.Tensor,
    targets: torch.Tensor,
    *,
    z_loss_weight: float = 1e-4,
    ignore_index: int = -100,
) -> dict:
    """Compute token Cross-Entropy loss plus PaLM/Chameleon auxiliary Output z-loss.

    - `logits`: shape `[..., vocab_size]`, `targets`: shape `[...]` (long).
    - Filter valid positions `valid = (targets != ignore_index)`.
    - `ce_loss = F.cross_entropy(flat_logits, flat_targets, ignore_index=ignore_index)`
    - `log_z = torch.logsumexp(flat_logits[valid], dim=-1)`
    - `z_loss = z_loss_weight * (log_z ** 2).mean()`
    - `total_loss = ce_loss + z_loss`
    Return dict of scalar PyTorch tensors:
      "total_loss", "ce_loss", "z_loss", "mean_log_z".
    """
    # TODO(Kata): 实现带 ignore_index 掩码的 Cross-Entropy + Output z-loss（保持可微梯度）
    raise NotImplementedError("TODO(Kata): implement compute_ce_with_z_loss")


def detect_loss_spikes(
    losses: list[float],
    grad_norms: list[float],
    *,
    ema_decay: float = 0.9,
    spike_z_thresh: float = 4.0,
    grad_norm_thresh: float = 5.0,
    warmup_steps: int = 10,
) -> dict:
    """Causal online EWMA detector for training Loss Spikes & Gradient Explosions.

    Must NOT allow detected spikes or non-finite values to corrupt running `ema_mean` / `ema_var`:
      - Initialize `ema_mean` and `ema_var = 1e-4` on the first finite step.
      - At step `t`:
          * If `loss` or `grad_norm` is NaN/Inf -> flag spike.
          * Else if `t >= warmup_steps`:
              std = sqrt(max(ema_var, 1e-8))
              if `(loss - ema_mean) > spike_z_thresh * std` or `grad_norm > grad_norm_thresh` -> flag spike.
          * ONLY if NOT flagged as spike (and finite), update causal EWMA:
              diff = loss - ema_mean
              ema_mean = ema_decay * ema_mean + (1 - ema_decay) * loss
              ema_var  = ema_decay * ema_var  + (1 - ema_decay) * (diff ** 2)
    Return dict:
      "spike_steps" (list[int]), "healthy_ema_mean" (float), "rollback_recommended" (bool: len(spike_steps) > 0).
    """
    # TODO(Kata): 实现严格因果隔离（不污染基线统计量）的在线 Loss Spike 与梯度爆炸检测器
    raise NotImplementedError("TODO(Kata): implement detect_loss_spikes")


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
    """Compute Chinchilla training-optimal (N_opt, D_opt) under C = 6*N*D and inference-aware over-training plan.

    1. Training-optimal closed form (Hoffmann et al. 2022):
         G = ((alpha * A) / (beta * B)) ** (1.0 / (alpha + beta))
         N_opt = G * ((compute_flops / 6.0) ** (beta / (alpha + beta)))
         D_opt = (1.0 / G) * ((compute_flops / 6.0) ** (alpha / (alpha + beta)))
         predicted_loss = E + A / (N_opt ** alpha) + B / (D_opt ** beta)
    2. Inference-aware optimal point (Sardana et al. 2024):
       - If `infer_tokens <= 0`: `inference_opt_N = N_opt`, `inference_opt_D = D_opt`, `overtrain_ratio = 1.0`.
       - If `infer_tokens > 0`: holding target loss fixed at `predicted_loss`, find smaller `N <= N_opt`
         (with `D(N) = (B / (predicted_loss - E - A / N^alpha))^(1/beta)`) that minimizes total lifecycle FLOPs
         `C_total(N) = 6 * N * D(N) + 2 * N * infer_tokens`.
         Set `overtrain_ratio = (inference_opt_D / inference_opt_N) / (D_opt / N_opt)`.

    Return dict with keys:
      "N_opt", "D_opt", "tokens_per_param", "predicted_loss",
      "inference_opt_N", "inference_opt_D", "overtrain_ratio".
    """
    # TODO(Kata): 实现 Chinchilla 闭式算力最优点求解及推理感知全生命周期过训规划器
    raise NotImplementedError("TODO(Kata): implement plan_chinchilla_compute")
