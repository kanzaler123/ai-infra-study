"""Stage 4 Fault-Injection Drills: Cross-Document Packing Leakage & Spike-Polluted EMA Blindness."""

from __future__ import annotations

import sys
from pathlib import Path

import torch
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import build_block_diagonal_causal_mask, detect_loss_spikes


def drill_1_naive_concat_without_block_diagonal_mask_leaks_across_docs() -> None:
    """Fault 1: Packing documents with a plain causal mask lets Doc 1 attend into unrelated Doc 0."""
    print("=== Drill 1: Sequence Packing 漏加块对角掩码导致跨文档注意力严重泄露 ===")
    torch.manual_seed(0)
    doc_ids = torch.tensor([0, 0, 0, 0, 1, 1, 1, 1])
    q, k, v = torch.randn(8, 16), torch.randn(8, 16), torch.randn(8, 16)
    k_mod, v_mod = k.clone(), v.clone()
    k_mod[:4] += 10.0
    v_mod[:4] += 25.0  # Completely change Doc 0 content

    # Buggy: plain lower-triangular causal mask ignores doc boundaries
    plain_mask = torch.tril(torch.ones((8, 8), dtype=torch.bool))
    out_bad_1 = F.softmax((q @ k.T).masked_fill(~plain_mask, float("-inf")), dim=-1) @ v
    out_bad_2 = F.softmax((q @ k_mod.T).masked_fill(~plain_mask, float("-inf")), dim=-1) @ v_mod
    bad_drift = (out_bad_1[4:] - out_bad_2[4:]).abs().max().item()

    # Fixed: block-diagonal causal mask strictly isolates docs
    good_mask = build_block_diagonal_causal_mask(doc_ids)
    out_ok_1 = F.softmax((q @ k.T).masked_fill(~good_mask, float("-inf")), dim=-1) @ v
    out_ok_2 = F.softmax((q @ k_mod.T).masked_fill(~good_mask, float("-inf")), dim=-1) @ v_mod
    good_drift = (out_ok_1[4:] - out_ok_2[4:]).abs().max().item()

    print(f"  [缺陷: 朴素因果掩码] 篡改 Doc 0 后 Doc 1 输出漂移 = {bad_drift:.4f} (严重串味!)")
    print(f"  [修复: 块对角掩码  ] 篡改 Doc 0 后 Doc 1 输出漂移 = {good_drift:.6f} (严格 0 泄露!)")
    assert bad_drift > 5.0 and good_drift == 0.0
    print("  [根治] Packing 必须同时配合 Block-Diagonal Mask (FlashAttention cu_seqlens) 与每文档重置 RoPE position_ids。\n")


def drill_2_polluting_ema_with_spike_hides_consecutive_divergence() -> None:
    """Fault 2: Updating running mean/variance with a huge spike blinds the detector to subsequent spikes."""
    print("=== Drill 2: 异常 Loss Spike 污染滑动方差，导致后续持续发散被彻底漏检 ===")
    losses = [2.5 + 0.01 * ((t % 3) - 1) for t in range(25)]
    grads = [0.7] * 25
    losses[15] = 40.0  # Huge spike
    losses[16] = 8.0   # Still catastrophically diverged (+5.5 above baseline!)
    losses[17] = 7.5

    # Fixed causal isolated detector catches ALL three diverged steps
    good = detect_loss_spikes(losses, grads, ema_decay=0.9, spike_z_thresh=4.0, warmup_steps=8)

    # Buggy detector blindly updates EMA with step 15's loss=40.0 -> variance explodes, masking steps 16 & 17!
    mean, var = losses[0], 1e-4
    bad_spikes = []
    for t, l in enumerate(losses):
        if t >= 8 and (l - mean) > 4.0 * (var**0.5):
            bad_spikes.append(t)
        diff = l - mean
        mean = 0.9 * mean + 0.1 * l
        var = 0.9 * var + 0.1 * (diff * diff)  # BUG: spike pollutes baseline!

    print(f"  [缺陷: 污染基线检测器] 仅报出 {bad_spikes} -> 放过了持续崩塌的步数 16、17!")
    print(f"  [修复: 隔离基线检测器] 精准捕获全部异常步 {good['spike_steps']} (健康均值={good['healthy_ema_mean']:.2f})")
    assert good["spike_steps"] == [15, 16, 17]
    assert 16 not in bad_spikes and 17 not in bad_spikes
    print("  [根治] 异常步与 NaN 必须严格隔离在基线统计之外，连续触发立即触发检查点回滚并跳过脏数据区间。\n")


if __name__ == "__main__":
    drill_1_naive_concat_without_block_diagonal_mask_leaks_across_docs()
    drill_2_polluting_ema_with_spike_hides_consecutive_divergence()
    print("All Data Pipeline & Stability fault drills completed cleanly.")
