"""Stage 4 Fault-Injection Drills: Training VRAM Misestimation & BF16 Weight Swamping."""

from __future__ import annotations

import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import static_training_memory_bytes, transformer_activation_bytes, zero_stage_ledger


def drill_1_2psi_weight_myth_vs_16psi_and_s2_activation_oom() -> None:
    """Fault 1: Assuming 7B BF16 training needs only 14GB causes instant OOM on 24GB/80GB GPUs."""
    print("=== Drill 1: 误把 7B 权重体积 (14GB) 当成训练显存导致瞬间 OOM ===")
    psi_7b = 7_000_000_000
    static = static_training_memory_bytes(psi_7b, precision="bf16_amp")
    act_none = transformer_activation_bytes(
        num_layers=32, batch_size=1, seq_len=4096, hidden_dim=4096, num_heads=32, checkpoint_mode="none"
    )
    act_sel = transformer_activation_bytes(
        num_layers=32, batch_size=1, seq_len=4096, hidden_dim=4096, num_heads=32, checkpoint_mode="selective"
    )
    z3_8 = zero_stage_ledger(psi_7b, dp_size=8, zero_stage=3)

    gb = 1e9
    print(f"  [误区] 仅看权重 BF16          = {static['weights_bytes']/gb:6.1f} GB")
    print(f"  [真相] 7B 全参静态显存 (16Ψ)  = {static['total_bytes']/gb:6.1f} GB (单张 80GB H100 都装不下!)")
    print(f"  [激活] s=4096 无重计算激活    = {act_none/gb:6.1f} GB -> 选择性重计算直降至 {act_sel/gb:5.1f} GB!")
    print(f"  [破局] 8 卡 ZeRO-3 单卡静态   = {z3_8['static_bytes_per_rank']/gb:6.1f} GB (降幅 {z3_8['memory_reduction_vs_ddp']:.1f}x)")
    assert static["total_bytes"] == 8 * static["weights_bytes"]
    assert act_sel < act_none * 0.25
    print("  [根治] 训练立项前必须按 16*Psi + 激活公式算账，组合使用 ZeRO/FSDP2 + Selective Checkpointing。\n")


def drill_2_pure_bf16_without_fp32_master_weight_swamping() -> None:
    """Fault 2: Updating BF16 weights directly without FP32 Master Weights causes total training freeze."""
    print("=== Drill 2: 省掉 FP32 Master Weights 直接在 BF16 上更新导致小梯度被 ULP 彻底吞没 ===")
    w_bf16 = torch.tensor([1.0], dtype=torch.bfloat16)
    w_fp32 = torch.tensor([1.0], dtype=torch.float32)
    lr_grad = 1e-4  # Smaller than 0.5 * ULP_BF16(1.0) ~= 3.9e-3!
    for _ in range(1000):
        w_bf16 = w_bf16 - torch.tensor([lr_grad], dtype=torch.bfloat16)
        w_fp32 = w_fp32 - lr_grad

    print(f"  1000 步 -1e-4 更新后 | 纯 BF16 权重 = {w_bf16.item():.6f} (纹丝不动! Loss 卡死)")
    print(f"  1000 步 -1e-4 更新后 | FP32 Master  = {w_fp32.to(torch.bfloat16).item():.6f} (精准收敛到 ~0.90)")
    assert abs(w_bf16.item() - 1.0) < 1e-6
    assert abs(w_fp32.item() - 0.9) < 1e-4
    print("  [根治] BF16 训练必须保留 4*Psi FP32 Master Weights（或采用随机舍入 Stochastic Rounding）。\n")


if __name__ == "__main__":
    drill_1_2psi_weight_myth_vs_16psi_and_s2_activation_oom()
    drill_2_pure_bf16_without_fp32_master_weight_swamping()
    print("All Training Memory & ZeRO fault drills completed cleanly.")
