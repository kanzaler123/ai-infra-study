import unittest

from starter import HardwareSpec, gemm_arithmetic_intensity, predict_roofline


class TestRooflineArithmetic(unittest.TestCase):
    def test_h100_ridge_point_and_gemm_regimes(self):
        h100 = HardwareSpec("H100 SXM BF16", peak_tflops=989.0, hbm_bw_tb_s=3.35)
        self.assertAlmostEqual(h100.ridge_point, 989.0 / 3.35, places=3)

        # Decode B=1 MatVec: M=1, K=4096, N=4096, BF16 => AI ~= 1.0 FLOPs/Byte -> memory-bound
        ai_decode = gemm_arithmetic_intensity(1, 4096, 4096, elem_bytes=2.0)
        self.assertAlmostEqual(ai_decode, 1.0, delta=0.01)
        pred_dec = predict_roofline(h100, ai_decode)
        self.assertEqual(pred_dec["regime"], "memory-bound")
        self.assertAlmostEqual(pred_dec["attainable_tflops"], 3.35 * ai_decode, places=2)

        # Large Prefill GEMM: M=4096, N=4096, K=4096, BF16 => AI = 1365.3 -> compute-bound
        ai_prefill = gemm_arithmetic_intensity(4096, 4096, 4096, elem_bytes=2.0)
        self.assertGreater(ai_prefill, h100.ridge_point)
        pred_pre = predict_roofline(h100, ai_prefill)
        self.assertEqual(pred_pre["regime"], "compute-bound")
        self.assertAlmostEqual(pred_pre["attainable_tflops"], 989.0, places=2)

    def test_empirical_discount_scales_roof_and_ridge(self):
        ideal = HardwareSpec("A100", 312.0, 2.04)
        emp = HardwareSpec("A100-emp", 312.0, 2.04, compute_eff=0.80, bw_eff=0.85)
        self.assertLess(emp.effective_peak_tflops, ideal.effective_peak_tflops)
        self.assertLess(emp.ridge_point, ideal.ridge_point)


if __name__ == "__main__":
    unittest.main()
