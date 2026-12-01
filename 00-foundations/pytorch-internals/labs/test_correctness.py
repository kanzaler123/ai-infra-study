import unittest

from starter import inspect_zero_copy_transpose, tensor_bytes_gib, transformer_layer_forward_flops


class TestPyTorchInternals(unittest.TestCase):
    def test_stride_zero_copy_and_contiguous_copy(self):
        info = inspect_zero_copy_transpose(8, 16)
        self.assertEqual(info["base_stride"], (16, 1))
        self.assertEqual(info["transposed_stride"], (1, 16))
        self.assertFalse(info["transposed_is_contiguous"])
        self.assertTrue(info["transpose_shares_storage"])
        self.assertTrue(info["contiguous_allocates_new_buffer"])

    def test_precision_bytes_and_gib_units(self):
        # 8B params in BF16 = 16 * 10^9 bytes ~= 14.901 GiB
        gib_bf16 = tensor_bytes_gib(8_000_000_000, "bf16")
        self.assertAlmostEqual(gib_bf16, 16_000_000_000 / (1024**3), places=5)
        gib_int4 = tensor_bytes_gib(8_000_000_000, "int4")
        self.assertAlmostEqual(gib_int4 * 4, gib_bf16, places=6)

    def test_transformer_attention_crossover(self):
        # Crossover where 4*S^2*d == 24*S*d^2 => S == 6*d
        d = 4096
        short = transformer_layer_forward_flops(1, 2048, d)
        self.assertGreater(short["linear_flops"], short["attn_flops"])
        crossover = transformer_layer_forward_flops(1, 6 * d, d)
        self.assertEqual(crossover["linear_flops"], crossover["attn_flops"])


if __name__ == "__main__":
    unittest.main()
