import importlib
import os
import sys
import unittest
from pathlib import Path
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

decode_attention_step_reference = mod.decode_attention_step_reference
decode_attention_with_kv_cache = mod.decode_attention_with_kv_cache
kv_cache_bytes = mod.kv_cache_bytes


class TestKVCachePhases(unittest.TestCase):
    def test_llama3_8b_32k_kv_cache_exact_gib(self):
        # Llama-3-8B: L=32, n_kv=8, d_head=128, BF16 (2B), S=32768 => exact 4.00 GiB
        total_bytes = kv_cache_bytes(
            num_layers=32,
            num_kv_heads=8,
            head_dim=128,
            seq_len=32768,
            batch_size=1,
            elem_bytes=2,
        )
        self.assertEqual(total_bytes, 4 * (1024**3))

    def test_batch_and_dtype_scaling_invariants(self):
        b1_bf16 = kv_cache_bytes(
            num_layers=28,
            num_kv_heads=4,
            head_dim=128,
            seq_len=32768,
            batch_size=1,
            elem_bytes=2,
        )
        # Qwen2.5-7B 32K BF16 = 1.75 GiB
        self.assertEqual(b1_bf16, int(1.75 * (1024**3)))
        b8_fp8 = kv_cache_bytes(
            num_layers=28,
            num_kv_heads=4,
            head_dim=128,
            seq_len=32768,
            batch_size=8,
            elem_bytes=1,
        )
        self.assertEqual(b8_fp8, 4 * b1_bf16)

    def test_cached_decode_matches_full_recompute_numerically_and_nbytes(self):
        torch.manual_seed(0)
        seq_len, head_dim = 48, 32
        q = torch.randn(seq_len, head_dim)
        k = torch.randn(seq_len, head_dim)
        v = torch.randn(seq_len, head_dim)

        ref = decode_attention_step_reference(q, k, v)
        out, cache_bytes = decode_attention_with_kv_cache(q, k, v)

        self.assertTrue(torch.allclose(ref, out, atol=1e-5, rtol=1e-4))
        expected = kv_cache_bytes(
            num_layers=1,
            num_kv_heads=1,
            head_dim=head_dim,
            seq_len=seq_len,
            batch_size=1,
            elem_bytes=4,  # float32
        )
        self.assertEqual(cache_bytes, expected)


if __name__ == "__main__":
    unittest.main()
