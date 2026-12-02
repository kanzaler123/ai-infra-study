"""Stage 3 Lab (Kata Exercise): Roofline Arithmetic Intensity, Ridge Point & Bottleneck Classifier.

运行验证：
  python scripts/run-labs.py --node roofline-arithmetic --mode exercise
核对参考答案：
  python scripts/run-labs.py --node roofline-arithmetic --mode solution
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HardwareSpec:
    name: str
    peak_tflops: float
    hbm_bw_tb_s: float
    compute_eff: float = 1.0
    bw_eff: float = 1.0

    @property
    def effective_peak_tflops(self) -> float:
        """Return empirical compute ceiling = peak_tflops * compute_eff."""
        # TODO(Kata): 乘以实测算力达成率 compute_eff 返回有效算力屋顶（TFLOPS）
        raise NotImplementedError("TODO(Kata): implement HardwareSpec.effective_peak_tflops")

    @property
    def effective_bw_tb_s(self) -> float:
        """Return empirical HBM bandwidth = hbm_bw_tb_s * bw_eff."""
        # TODO(Kata): 乘以实测带宽达成率 bw_eff 返回有效显存带宽（TB/s）
        raise NotImplementedError("TODO(Kata): implement HardwareSpec.effective_bw_tb_s")

    @property
    def ridge_point(self) -> float:
        """Arithmetic intensity crossover (FLOPs/Byte) = effective_peak_tflops / effective_bw_tb_s."""
        # TODO(Kata): 用有效算力屋顶除以有效显存带宽，得到硬件拐点 AI* (FLOPs/Byte)
        raise NotImplementedError("TODO(Kata): implement HardwareSpec.ridge_point")


def gemm_arithmetic_intensity(m: int, n: int, k: int, elem_bytes: float = 2.0) -> float:
    """Compute AI = 2*M*N*K / ((M*K + K*N + M*N) * elem_bytes).

    Args:
        m: Batch / sequence token dimension M.
        n: Output feature dimension N.
        k: Reduction dimension K.
        elem_bytes: Bytes per element (2.0 for BF16/FP16, 4.0 for FP32, 1.0 for FP8).
    """
    # TODO(Kata): 计算理论最小片外访存字节数 (MK + KN + MN) * elem_bytes 与 2*M*N*K 浮点运算量之比
    raise NotImplementedError("TODO(Kata): implement gemm_arithmetic_intensity")


def predict_roofline(hw: HardwareSpec, ai_flops_per_byte: float) -> dict:
    """First-order Roofline upper bound (ideal or empirical).

    Returns a dict with keys:
      - "ridge_point": float, hw.ridge_point
      - "attainable_tflops": float, min(hw.effective_peak_tflops, hw.effective_bw_tb_s * ai_flops_per_byte)
      - "regime": "memory-bound" if ai < 0.9 * ridge,
                  "compute-bound" if ai > 1.1 * ridge,
                  else "balanced"
    """
    # TODO(Kata): 计算斜坡可达性能与屋顶取 min，并按 [0.9*ridge, 1.1*ridge] 边界判定瓶颈区间
    raise NotImplementedError("TODO(Kata): implement predict_roofline")
