import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
TARGET = os.environ.get("LAB_TARGET", "exercise")
mod = importlib.import_module(TARGET)

static_training_memory_bytes = mod.static_training_memory_bytes
transformer_activation_bytes = mod.transformer_activation_bytes
zero_stage_ledger = mod.zero_stage_ledger


class TestTrainMemoryZero(unittest.TestCase):
    def test_static_16psi_and_18psi_ledgers(self):
        psi = 7_000_000_000
        fp32 = static_training_memory_bytes(psi, precision="fp32")
        bf16 = static_training_memory_bytes(psi, precision="bf16_amp", fp32_grad_accum=False)
        bf16_g32 = static_training_memory_bytes(psi, precision="bf16_amp", fp32_grad_accum=True)

        self.assertEqual(fp32["total_bytes"], 16 * psi)
        self.assertEqual(fp32["master_weights_bytes"], 0)
        self.assertEqual(bf16["total_bytes"], 16 * psi)
        self.assertEqual(bf16["master_weights_bytes"], 4 * psi)
        self.assertEqual(bf16_g32["total_bytes"], 18 * psi)

    def test_activation_checkpointing_modes_and_tp_scaling(self):
        # 7B-like layer: L=32, b=1, s=4096, h=4096, a=32
        act_none = transformer_activation_bytes(
            num_layers=32, batch_size=1, seq_len=4096, hidden_dim=4096, num_heads=32, tp_size=1, checkpoint_mode="none"
        )
        act_sel = transformer_activation_bytes(
            num_layers=32, batch_size=1, seq_len=4096, hidden_dim=4096, num_heads=32, tp_size=1, checkpoint_mode="selective"
        )
        act_full = transformer_activation_bytes(
            num_layers=32, batch_size=1, seq_len=4096, hidden_dim=4096, num_heads=32, tp_size=1, checkpoint_mode="full"
        )
        # Check exact formulas: none = 32*4096*4096*(34 + 160) = 194 * 32 * 4096^2
        self.assertEqual(act_none, 32 * 4096 * 4096 * 194)
        self.assertEqual(act_sel, 32 * 4096 * 4096 * 34)
        self.assertEqual(act_full, 32 * 4096 * 4096 * 2)
        self.assertLess(act_full, act_sel)
        self.assertLess(act_sel, act_none)

    def test_zero_1_2_3_memory_and_communication_invariants(self):
        psi = 7_000_000_000
        z0 = zero_stage_ledger(psi, dp_size=8, zero_stage=0, elem_bytes=2)
        z1 = zero_stage_ledger(psi, dp_size=8, zero_stage=1, elem_bytes=2)
        z2 = zero_stage_ledger(psi, dp_size=8, zero_stage=2, elem_bytes=2)
        z3 = zero_stage_ledger(psi, dp_size=8, zero_stage=3, elem_bytes=2)

        # 7B on 8 GPUs: 112 GB -> 38.5 GB -> 26.25 GB -> 14.0 GB
        self.assertAlmostEqual(z0["static_bytes_per_rank"] / 1e9, 112.0, places=4)
        self.assertAlmostEqual(z1["static_bytes_per_rank"] / 1e9, 38.5, places=4)
        self.assertAlmostEqual(z2["static_bytes_per_rank"] / 1e9, 26.25, places=4)
        self.assertAlmostEqual(z3["static_bytes_per_rank"] / 1e9, 14.0, places=4)

        # Crucial ZeRO invariant: ZeRO-1 and ZeRO-2 add ZERO extra comm vs DDP; ZeRO-3 adds exact +50%
        self.assertAlmostEqual(z1["comm_bytes_per_rank"], z0["comm_bytes_per_rank"], places=4)
        self.assertAlmostEqual(z2["comm_bytes_per_rank"], z0["comm_bytes_per_rank"], places=4)
        self.assertAlmostEqual(z3["comm_bytes_per_rank"] / z0["comm_bytes_per_rank"], 1.5, places=6)


if __name__ == "__main__":
    unittest.main()
