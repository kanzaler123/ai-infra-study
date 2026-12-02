"""Stage 4 Lab (Reference Solution): Training Memory Ledger (16*Psi, Activations, Checkpointing) & ZeRO-1/2/3."""

from __future__ import annotations


def static_training_memory_bytes(
    num_params: int,
    *,
    precision: str = "bf16_amp",
    fp32_grad_accum: bool = False,
) -> dict:
    """Exact byte breakdown of static model state for AdamW training.

    Modes:
      - "fp32": weights=4*Psi, grads=4*Psi, master_weights=0, opt_m=4*Psi, opt_v=4*Psi -> total=16*Psi
      - "bf16_amp": weights=2*Psi, grads=(4*Psi if fp32_grad_accum else 2*Psi),
                    master_weights=4*Psi, opt_m=4*Psi, opt_v=4*Psi -> total=16*Psi (or 18*Psi)
    """
    psi = int(num_params)
    if precision == "fp32":
        weights = 4 * psi
        grads = 4 * psi
        master_weights = 0
    elif precision == "bf16_amp":
        weights = 2 * psi
        grads = 4 * psi if fp32_grad_accum else 2 * psi
        master_weights = 4 * psi
    else:
        raise ValueError(f"Unsupported precision: {precision}")

    opt_m = 4 * psi
    opt_v = 4 * psi
    total = weights + grads + master_weights + opt_m + opt_v
    return {
        "weights_bytes": weights,
        "grads_bytes": grads,
        "master_weights_bytes": master_weights,
        "opt_m_bytes": opt_m,
        "opt_v_bytes": opt_v,
        "total_bytes": total,
    }


def transformer_activation_bytes(
    *,
    num_layers: int,
    batch_size: int,
    seq_len: int,
    hidden_dim: int,
    num_heads: int,
    tp_size: int = 1,
    checkpoint_mode: str = "none",
) -> int:
    """Megatron-LM v3 per-rank BF16 activation memory formula across checkpointing modes.

    - "none":      L * s * b * h * (10 + 24/tp + 5 * a * s / (h * tp))
    - "selective": L * s * b * h * (10 + 24/tp)   (recomputes O(s^2) attention scores/softmax/dropout)
    - "full":      L * 2 * s * b * h              (stores only BF16 input tensor per layer)
    """
    s, b, h, a, t = seq_len, batch_size, hidden_dim, num_heads, tp_size
    if checkpoint_mode == "none":
        per_layer = s * b * h * (10.0 + 24.0 / t + (5.0 * a * s) / (h * t))
    elif checkpoint_mode == "selective":
        per_layer = s * b * h * (10.0 + 24.0 / t)
    elif checkpoint_mode == "full":
        per_layer = 2.0 * s * b * h
    else:
        raise ValueError(f"Unsupported checkpoint_mode: {checkpoint_mode}")
    return int(round(num_layers * per_layer))


def zero_stage_ledger(
    num_params: int,
    dp_size: int,
    *,
    zero_stage: int,
    elem_bytes: int = 2,
) -> dict:
    """Exact per-rank static memory (Bytes) & per-step communication volume for DDP (0) and ZeRO-1/2/3.

    Assumes standard BF16 mixed-precision + AdamW (2*Psi params, 2*Psi grads, 12*Psi FP32 optimizer state).
    Per-rank comm elements per step:
      - Stage 0 (DDP), 1 (ZeRO-1), 2 (ZeRO-2): 2 * (N - 1) / N * Psi
      - Stage 3 (ZeRO-3 / FSDP):               3 * (N - 1) / N * Psi  (+50% from forward param AllGather)
    """
    psi = float(num_params)
    n = int(dp_size)
    if n < 1:
        raise ValueError("dp_size must be >= 1")
    if zero_stage == 0:
        static_bytes = 16.0 * psi
        comm_factor = 2.0
    elif zero_stage == 1:
        static_bytes = 4.0 * psi + (12.0 * psi) / n
        comm_factor = 2.0
    elif zero_stage == 2:
        static_bytes = 2.0 * psi + (14.0 * psi) / n
        comm_factor = 2.0
    elif zero_stage == 3:
        static_bytes = (16.0 * psi) / n
        comm_factor = 3.0
    else:
        raise ValueError("zero_stage must be in {0, 1, 2, 3}")

    ring_scale = (n - 1) / n
    comm_elements = comm_factor * ring_scale * psi
    comm_bytes = comm_elements * elem_bytes
    return {
        "zero_stage": zero_stage,
        "dp_size": n,
        "static_bytes_per_rank": static_bytes,
        "memory_reduction_vs_ddp": (16.0 * psi) / static_bytes,
        "comm_elements_per_rank": comm_elements,
        "comm_bytes_per_rank": comm_bytes,
        "comm_multiplier_psi": comm_factor,
    }
