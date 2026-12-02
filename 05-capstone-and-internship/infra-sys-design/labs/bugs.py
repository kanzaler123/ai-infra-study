"""Stage 5 Fault-Injection Drills (`infra-sys-design`).

Demonstrates 3 classic AI Infra whiteboard estimation blunders against `solution.py`:
  1. Using MHA query heads (64) instead of GQA KV heads (8) overestimates Llama-3-70B KV by 8x!
  2. Treating ZeRO-3 comm as 2*Psi instead of 3*Psi underestimates FSDP Full-Shard traffic by 33%.
  3. Computing $/1M tokens with peak batch throughput instead of SLO Goodput understates real cost.
"""

from __future__ import annotations

from solution import (
    GpuSpec,
    ModelSpec,
    estimate_cluster_and_cost,
    kv_bytes_per_token,
    max_kv_concurrency,
    zero_and_tp_comm_analysis,
)

H100 = GpuSpec("H100 SXM", hbm_gb=80.0, hbm_bw_tbps=3.35, peak_tflops=989.0, usd_per_hour=3.0)


def drill_1_mha_vs_gqa_8x_blunder() -> None:
    llama70_gqa = ModelSpec("Llama-3-70B (GQA)", 70.6, layers=80, n_kv_heads=8, head_dim=128)
    llama70_mha_bug = ModelSpec("Llama-3-70B (MHA bug)", 70.6, layers=80, n_kv_heads=64, head_dim=128)
    kv_good = kv_bytes_per_token(llama70_gqa)
    kv_bad = kv_bytes_per_token(llama70_mha_bug)
    c_good = max_kv_concurrency(llama70_gqa, H100, seq_len=16384, tp=4)
    c_bad = max_kv_concurrency(llama70_mha_bug, H100, seq_len=16384, tp=4)
    assert kv_bad == 8 * kv_good and c_bad == 3 and c_good == 26
    print(
        f"[BUG 1 REPRODUCED] MHA-vs-GQA mistake: KV={kv_bad/1024:.0f}KB/tok (8x wrong!) "
        f"-> predicts max_conc={c_bad} instead of true {c_good}"
    )


def drill_2_zero3_comm_underestimate() -> None:
    z2 = zero_and_tp_comm_analysis(70.0, dp=8, tp=8, hidden_dim=8192, seq_len=4096, batch_size=1, zero_stage=2)
    z3 = zero_and_tp_comm_analysis(70.0, dp=8, tp=8, hidden_dim=8192, seq_len=4096, batch_size=1, zero_stage=3)
    assert z3["zero_comm_gb"] > z2["zero_comm_gb"] * 1.49
    print(
        f"[BUG 2 REPRODUCED] ZeRO-3 comm is {z3['zero_comm_gb']:.1f} GB/step (3*Psi), "
        f"NOT ZeRO-2's {z2['zero_comm_gb']:.1f} GB/step (missing forward AllGather undercounts by 33%!)"
    )


def drill_3_raw_throughput_vs_goodput_cost() -> None:
    # Raw saturated throughput = 2500 tok/s (violating TPOT SLO), true SLO Goodput = 800 tok/s
    fake_cost = estimate_cluster_and_cost(70.0, 1.0, 1.0, H100, 0.45, serving_goodput_tok_s=2500.0)["usd_per_1m_output_tokens"]
    true_cost = estimate_cluster_and_cost(70.0, 1.0, 1.0, H100, 0.45, serving_goodput_tok_s=800.0)["usd_per_1m_output_tokens"]
    assert true_cost > fake_cost * 3.0
    print(
        f"[BUG 3 REPRODUCED] Raw peak throughput claims ${fake_cost:.3f}/1M tok, "
        f"while true SLO Goodput costs ${true_cost:.3f}/1M tok ({true_cost/fake_cost:.2f}x higher!)"
    )


if __name__ == "__main__":
    drill_1_mha_vs_gqa_8x_blunder()
    drill_2_zero3_comm_underestimate()
    drill_3_raw_throughput_vs_goodput_cost()
    print("All 3 Infra System Design estimation drills verified.")
