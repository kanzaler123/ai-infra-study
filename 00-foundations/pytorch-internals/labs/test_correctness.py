import importlib
import os
import unittest

import torch

mod = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
inspect_zero_copy_transpose = mod.inspect_zero_copy_transpose
tensor_bytes_gib = mod.tensor_bytes_gib
transformer_layer_forward_flops = mod.transformer_layer_forward_flops
compute_element_byte_address = mod.compute_element_byte_address
safe_flatten_view_or_copy = mod.safe_flatten_view_or_copy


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
        gib_int4 = tensor_bytes_gib(8_000_000_000, "INT4")
        self.assertAlmostEqual(gib_int4 * 4, gib_bf16, places=6)
        with self.assertRaises(ValueError):
            tensor_bytes_gib(1024, "fp64_unknown")

    def test_transformer_attention_crossover(self):
        # Crossover where 4*S^2*d == 24*S*d^2 => S == 6*d
        d = 4096
        short = transformer_layer_forward_flops(1, 2048, d)
        self.assertGreater(short["linear_flops"], short["attn_flops"])
        self.assertEqual(short["total_flops"], short["linear_flops"] + short["attn_flops"])
        crossover = transformer_layer_forward_flops(1, 6 * d, d)
        self.assertEqual(crossover["linear_flops"], crossover["attn_flops"])

    def test_element_byte_address_matches_real_pytorch_view(self):
        base = torch.arange(120, dtype=torch.float32).reshape(10, 12)
        view = base[2:8, 3:11].transpose(0, 1)  # shape (8, 6), non-zero storage_offset & swapped strides
        base_storage_ptr = view.untyped_storage().data_ptr()

        for i, j in [(0, 0), (3, 4), (7, 5)]:
            expected_ptr = view[i, j].data_ptr()
            computed_ptr = compute_element_byte_address(
                base_ptr=base_storage_ptr,
                indices=(i, j),
                strides=tuple(view.stride()),
                storage_offset=view.storage_offset(),
                element_size=view.element_size(),
            )
            self.assertEqual(computed_ptr, expected_ptr)

        with self.assertRaises(ValueError):
            compute_element_byte_address(base_storage_ptr, (0,), (1, 12), 0, 4)

    def test_safe_flatten_view_or_copy_detects_implicit_copy(self):
        x = torch.arange(24, dtype=torch.float32).reshape(4, 6)
        flat_contig, copied_contig = safe_flatten_view_or_copy(x)
        self.assertFalse(copied_contig)
        self.assertEqual(flat_contig.data_ptr(), x.data_ptr())
        self.assertTrue(torch.equal(flat_contig, x.reshape(-1)))

        x_t = x.transpose(0, 1)
        flat_t, copied_t = safe_flatten_view_or_copy(x_t)
        self.assertTrue(copied_t)
        self.assertNotEqual(flat_t.data_ptr(), x_t.data_ptr())
        self.assertTrue(torch.equal(flat_t, x_t.reshape(-1)))


if __name__ == "__main__":
    unittest.main()
