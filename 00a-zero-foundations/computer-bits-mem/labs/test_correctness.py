"""Stage 0A · computer-bits-mem 自动化单元测试。"""

from __future__ import annotations

import importlib
import math
import os
import struct
import unittest

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestComputerBitsMem(unittest.TestCase):
    def test_inspect_fp32_bits_normal_and_special_values(self) -> None:
        one = mod.inspect_fp32_bits(1.0)
        self.assertEqual(one["sign"], 0)
        self.assertEqual(one["exponent_bits"], "01111111")
        self.assertEqual(one["mantissa_bits"], "0" * 23)
        self.assertEqual(one["exponent_unbiased"], 0)
        self.assertEqual(one["kind"], "normal")

        neg_half = mod.inspect_fp32_bits(-0.5)
        self.assertEqual(neg_half["sign"], 1)
        self.assertEqual(neg_half["exponent_unbiased"], -1)
        self.assertEqual(neg_half["kind"], "normal")

        self.assertEqual(mod.inspect_fp32_bits(0.0)["kind"], "zero")
        self.assertIsNone(mod.inspect_fp32_bits(0.0)["exponent_unbiased"])
        self.assertEqual(mod.inspect_fp32_bits(float("inf"))["kind"], "inf")
        self.assertEqual(mod.inspect_fp32_bits(float("nan"))["kind"], "nan")
        # 最小 FP32 次正规数 2^-149
        self.assertEqual(mod.inspect_fp32_bits(2.0**-149)["kind"], "subnormal")

    def test_simulate_bf16_round_rne_and_dynamic_range(self) -> None:
        # 1.0 精确表示
        self.assertEqual(mod.simulate_bf16_round(1.0), 1.0)
        # 大动态范围（远超 FP16 上限 65504），BF16 保留 8 位指数不溢出
        large = mod.simulate_bf16_round(1e30)
        self.assertTrue(math.isfinite(large))
        self.assertTrue(math.isclose(large, 1e30, rel_tol=1e-2))

        # 精确检验 Round-to-Nearest-Even (RNE) 刚好卡在半步长 0x8000 的行为：
        # 1.0 (LSB=0) + 0.5 ULP (0x3F808000) -> 应舍入回 1.0 (0x3F800000，偶数)
        tie_even = struct.unpack(">f", struct.pack(">I", 0x3F808000))[0]
        self.assertEqual(mod.simulate_bf16_round(tie_even), 1.0)
        # 1.0 + 1 ULP (LSB=1, 0x3F810000) + 0.5 ULP (0x3F818000) -> 应进位到 0x3F820000 (偶数)
        tie_odd = struct.unpack(">f", struct.pack(">I", 0x3F818000))[0]
        expected_up = struct.unpack(">f", struct.pack(">I", 0x3F820000))[0]
        self.assertEqual(mod.simulate_bf16_round(tie_odd), expected_up)

        # Inf & NaN
        self.assertTrue(math.isinf(mod.simulate_bf16_round(float("-inf"))))
        self.assertTrue(math.isnan(mod.simulate_bf16_round(float("nan"))))

    def test_estimate_model_memory_bytes_across_dtypes(self) -> None:
        # 8B 模型，32 层，8 个 GQA KV 头，head_dim=128，上下文 4096 Token，BF16
        res_bf16 = mod.estimate_model_memory_bytes(
            num_params=8_000_000_000,
            dtype="BF16",
            kv_tokens=4096,
            num_layers=32,
            num_kv_heads=8,
            head_dim=128,
        )
        self.assertEqual(res_bf16["weights_bytes"], 16_000_000_000)
        self.assertEqual(res_bf16["kv_cache_bytes"], 2 * 32 * 8 * 128 * 4096 * 2)
        self.assertEqual(res_bf16["total_bytes"], res_bf16["weights_bytes"] + res_bf16["kv_cache_bytes"])

        # INT4 仅权重应为 FP32 的 1/8
        res_int4 = mod.estimate_model_memory_bytes(num_params=7_000_000_000, dtype="int4")
        self.assertEqual(res_int4["weights_bytes"], 3_500_000_000)
        self.assertEqual(res_int4["kv_cache_bytes"], 0)

    def test_estimate_transfer_time_ms_latency_vs_bandwidth(self) -> None:
        # 14 GB 权重经 25 GB/s PCIe，固定延迟 0.02 ms -> 560.02 ms
        t_pcie = mod.estimate_transfer_time_ms(14_000_000_000, bandwidth_gbps=25.0, latency_ms=0.02)
        self.assertAlmostEqual(t_pcie, 560.02, places=6)

        # 100 KB 小包经 10 ms 延迟、1 GB/s 链路 -> 10.1 ms（延迟主导）
        t_small = mod.estimate_transfer_time_ms(100_000, bandwidth_gbps=1.0, latency_ms=10.0)
        self.assertAlmostEqual(t_small, 10.1, places=6)

    def test_invalid_arguments_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            mod.estimate_model_memory_bytes(100, dtype="fp64")
        with self.assertRaises(ValueError):
            mod.estimate_model_memory_bytes(-1, dtype="bf16")
        with self.assertRaises(ValueError):
            mod.estimate_transfer_time_ms(1000, bandwidth_gbps=0.0)
        with self.assertRaises(ValueError):
            mod.estimate_transfer_time_ms(-5, bandwidth_gbps=10.0)


if __name__ == "__main__":
    unittest.main()
