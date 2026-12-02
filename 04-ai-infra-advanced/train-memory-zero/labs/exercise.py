"""Stage 4 Lab (Kata Exercise): Training Memory Ledger (16*Psi, Activations, Checkpointing) & ZeRO-1/2/3.

运行验证：
  python scripts/run-labs.py --node train-memory-zero --mode exercise
核对参考答案：
  python scripts/run-labs.py --node train-memory-zero --mode solution
"""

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

    Return dict with keys:
      "weights_bytes", "grads_bytes", "master_weights_bytes", "opt_m_bytes", "opt_v_bytes", "total_bytes".
    """
    # TODO(Kata): 逐项核算 FP32 / BF16 混合精度 + AdamW 的静态显存组成（16*Psi / 18*Psi 字节）
    raise NotImplementedError("TODO(Kata): implement static_training_memory_bytes")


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
    - "selective": L * s * b * h * (10 + 24/tp)
    - "full":      L * 2 * s * b * h
    Return integer bytes (rounded).
    """
    # TODO(Kata): 实现标准 / 选择性重计算 / 全量重计算三种模式下的 Transformer 动态激活显存公式
    raise NotImplementedError("TODO(Kata): implement transformer_activation_bytes")


def zero_stage_ledger(
    num_params: int,
    dp_size: int,
    *,
    zero_stage: int,
    elem_bytes: int = 2,
) -> dict:
    """Exact per-rank static memory (Bytes) & per-step communication volume for DDP (0) and ZeRO-1/2/3.

    Static memory per rank:
      - stage 0 (DDP):    16 * Psi
      - stage 1 (ZeRO-1): 4 * Psi + 12 * Psi / N
      - stage 2 (ZeRO-2): 2 * Psi + 14 * Psi / N
      - stage 3 (ZeRO-3): 16 * Psi / N
    Per-rank comm elements: comm_factor * ((N - 1) / N) * Psi, where comm_factor is 2 for stages 0/1/2 and 3 for stage 3.

    Return dict with keys:
      "zero_stage", "dp_size", "static_bytes_per_rank", "memory_reduction_vs_ddp",
      "comm_elements_per_rank", "comm_bytes_per_rank", "comm_multiplier_psi".
    """
    # TODO(Kata): 核算 DDP 与 ZeRO-1/2/3 的单卡静态显存与单步通信量（验证 2*Psi vs 3*Psi）
    raise NotImplementedError("TODO(Kata): implement zero_stage_ledger")
