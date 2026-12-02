"""Stage 3 Fault-Injection Drills: Roofline Modeling Pitfalls in Production."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from solution import HardwareSpec, gemm_arithmetic_intensity, predict_roofline


def drill_1_sparse_marketing_spec_misdiagnosis() -> None:
    """Fault 1: Using 2:4 sparse / FP16-accum marketing TFLOPS distorts Ridge Point by 2x."""
    print("=== Drill 1: 误用 2:4 稀疏/宣传算力导致 Roofline 拐点误判 2x ===")
    # RTX 4090 BF16 FP32-accum real dense peak = 165.2 TFLOPS; marketing sheet quotes 330.3 (or 660 sparse)
    real_4090 = HardwareSpec("RTX 4090 Dense (FP32-accum)", peak_tflops=165.2, hbm_bw_tb_s=1.008)
    buggy_4090 = HardwareSpec("RTX 4090 Marketing Sheet", peak_tflops=660.6, hbm_bw_tb_s=1.008)

    # Batch=200 GEMM (M=200, N=4096, K=4096, BF16): AI ~= 190.7 FLOPs/Byte
    ai = gemm_arithmetic_intensity(200, 4096, 4096, elem_bytes=2.0)
    real_pred = predict_roofline(real_4090, ai)
    buggy_pred = predict_roofline(buggy_4090, ai)

    print(f"  GEMM M=200 AI = {ai:.1f} FLOPs/Byte")
    print(f"  [真实稠密规格] Ridge={real_pred['ridge_point']:.1f} -> regime={real_pred['regime']} (已撞上算力顶!)")
    print(f"  [误用稀疏标称] Ridge={buggy_pred['ridge_point']:.1f} -> regime={buggy_pred['regime']} (误诊为访存受限!)")
    assert real_pred["regime"] == "compute-bound"
    assert buggy_pred["regime"] == "memory-bound"
    print("  [根治] 永远用 Dense 实测累加精度（及 compute_eff/bw_eff 经验折扣）构建 Roofline 屋顶。\n")


def drill_2_wrong_treatment_for_decode_matvec() -> None:
    """Fault 2: Buying 3x compute GPU (FP8 TC) barely speeds up B=1 Decode if HBM BW is unchanged."""
    print("=== Drill 2: 对 Memory-bound Decode 盲目升级算力（治错病）===")
    h100_bf16 = HardwareSpec("H100 BF16", peak_tflops=989.0, hbm_bw_tb_s=3.35)
    h100_fp8_weights_bf16_read = HardwareSpec("H100 FP8 Compute (still BF16 read)", peak_tflops=1979.0, hbm_bw_tb_s=3.35)

    # B=1 Decode MatVec still reading BF16 weights (elem_bytes=2)
    ai_bf16 = gemm_arithmetic_intensity(1, 4096, 4096, elem_bytes=2.0)
    p_bf16 = predict_roofline(h100_bf16, ai_bf16)
    p_fp8_wrong = predict_roofline(h100_fp8_weights_bf16_read, ai_bf16)

    # Correct treatment: shrink weight bytes to INT4 (0.5B) -> AI jumps 4x
    ai_int4 = gemm_arithmetic_intensity(1, 4096, 4096, elem_bytes=0.5)
    p_int4 = predict_roofline(h100_bf16, ai_int4)

    print(f"  B=1 BF16 Decode (仅加倍算力): {p_bf16['attainable_tflops']:.2f} -> {p_fp8_wrong['attainable_tflops']:.2f} TFLOPS (加速 1.00x!)")
    print(f"  B=1 INT4 量化 (压减搬运字节): {p_bf16['attainable_tflops']:.2f} -> {p_int4['attainable_tflops']:.2f} TFLOPS (加速 {p_int4['attainable_tflops']/p_bf16['attainable_tflops']:.2f}x!)")
    assert abs(p_fp8_wrong["attainable_tflops"] - p_bf16["attainable_tflops"]) < 1e-9
    assert p_int4["attainable_tflops"] > 3.9 * p_bf16["attainable_tflops"]
    print("  [根治] 在斜坡左侧（AI < AI*），只有减小 Bytes（量化/融合）或增大 Batch 才能提速。\n")


if __name__ == "__main__":
    drill_1_sparse_marketing_spec_misdiagnosis()
    drill_2_wrong_treatment_for_decode_matvec()
    print("All Roofline fault drills completed cleanly.")
