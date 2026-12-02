"""Stage 3 Lab (Reference Solution): Roofline Arithmetic Intensity, Ridge Point & Bottleneck Classifier."""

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
        return self.peak_tflops * self.compute_eff

    @property
    def effective_bw_tb_s(self) -> float:
        return self.hbm_bw_tb_s * self.bw_eff

    @property
    def ridge_point(self) -> float:
        """Arithmetic intensity crossover (FLOPs/Byte) = TFLOPS / (TB/s)."""
        return self.effective_peak_tflops / self.effective_bw_tb_s


def gemm_arithmetic_intensity(m: int, n: int, k: int, elem_bytes: float = 2.0) -> float:
    """Compute AI = 2*M*N*K / ((M*K + K*N + M*N) * elem_bytes)."""
    flops = 2.0 * m * n * k
    bytes_moved = (m * k + k * n + m * n) * elem_bytes
    return flops / bytes_moved


def predict_roofline(hw: HardwareSpec, ai_flops_per_byte: float) -> dict:
    """First-order Roofline upper bound (ideal or empirical)."""
    mem_tflops = hw.effective_bw_tb_s * ai_flops_per_byte
    attainable = min(hw.effective_peak_tflops, mem_tflops)
    ridge = hw.ridge_point
    if ai_flops_per_byte < ridge * 0.9:
        regime = "memory-bound"
    elif ai_flops_per_byte > ridge * 1.1:
        regime = "compute-bound"
    else:
        regime = "balanced"
    return {
        "ridge_point": ridge,
        "attainable_tflops": attainable,
        "regime": regime,
    }
