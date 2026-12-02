"""Stage 3 Fault-Injection Drills: KV Cache Ledger & Causal Decode Bugs."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import decode_attention_step_reference, decode_attention_with_kv_cache, kv_cache_bytes


def drill_1_confusing_q_heads_with_kv_heads_oom() -> None:
    """Fault 1: Using num_q_heads instead of num_kv_heads (or forgetting factor 2) misestimates capacity."""
    print("=== Drill 1: 混淆 n_q 与 n_kv 或漏算因子 2 导致显存预算严重失真 ===")
    # Llama-3-8B: L=32, n_q=32, n_kv=8, d_head=128, BF16, S=32768
    exact_gqa = kv_cache_bytes(num_layers=32, num_kv_heads=8, head_dim=128, seq_len=32768, elem_bytes=2)
    wrong_mha = kv_cache_bytes(num_layers=32, num_kv_heads=32, head_dim=128, seq_len=32768, elem_bytes=2)
    wrong_missing_2 = exact_gqa // 2  # Forgot both K and V!

    gib = 1024**3
    print(f"  Llama-3-8B @ 32K 精确 GQA KV = {exact_gqa / gib:.2f} GiB")
    print(f"  [Bug A: 误代 n_q=32]          = {wrong_mha / gib:.2f} GiB (高估 4x，白白少开 4 倍并发!)")
    print(f"  [Bug B: 漏乘 K/V 因子 2]      = {wrong_missing_2 / gib:.2f} GiB (低估 50%，上线并发直接 OOM!)")
    assert exact_gqa == 4 * gib
    assert wrong_mha == 4 * exact_gqa
    assert wrong_missing_2 * 2 == exact_gqa
    print("  [根治] 永远核对 config.json 的 num_key_value_heads，并牢记标准 MHA/GQA 有 2x(K+V) 因子。\n")


def drill_2_off_by_one_kv_slice_or_future_leak() -> None:
    """Fault 2: Reading uninitialized future KV slots (k_cache[:t+2] or full k_cache) silently corrupts decode."""
    print("=== Drill 2: 增量解码 KV 切片越界 / 未清零缓存导致隐蔽精度崩塌 ===")
    torch.manual_seed(0)
    s, d = 16, 32
    q, k, v = torch.randn(s, d), torch.randn(s, d), torch.randn(s, d)

    ref = decode_attention_step_reference(q, k, v)
    good_out, _ = decode_attention_with_kv_cache(q, k, v)
    good_err = (ref - good_out).abs().max().item()

    # Buggy decode: accidentally omits causal slice boundary (reads garbage / future tokens in cache)
    scale = 1.0 / math.sqrt(d)
    k_cache = torch.full((s, d), 5.0)  # Simulates dirty uninitialized memory from previous request!
    v_cache = torch.full((s, d), 5.0)
    bad_outputs = []
    for t in range(s):
        k_cache[t] = k[t]
        v_cache[t] = v[t]
        # BUG: off-by-one reads t+2 instead of t+1 (leaking 1 dirty slot into softmax!)
        end = min(s, t + 2)
        probs = torch.softmax((q[t : t + 1] @ k_cache[:end].T) * scale, dim=-1)
        bad_outputs.append(probs @ v_cache[:end])
    bad_out = torch.cat(bad_outputs, dim=0)
    bad_err = (ref - bad_out).abs().max().item()

    print(f"  正确增量解码 max_err     = {good_err:.2e}")
    print(f"  越界读 1 个脏槽位 max_err = {bad_err:.2e} (输出被历史请求残留 KV 彻底污染!)")
    assert good_err < 1e-5
    assert bad_err > 1.0
    print("  [根治] 严格按 seq_len 边界切片 [:t+1]，在 Attention Kernel 中对越界 KV 位置填 -inf。\n")


if __name__ == "__main__":
    drill_1_confusing_q_heads_with_kv_heads_oom()
    drill_2_off_by_one_kv_slice_or_future_leak()
    print("All KV Cache fault drills completed cleanly.")
