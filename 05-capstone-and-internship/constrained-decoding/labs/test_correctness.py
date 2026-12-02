import importlib
import json
import math
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

TARGET = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
TinyJsonObjectFSM = TARGET.TinyJsonObjectFSM
constrained_greedy_decode = TARGET.constrained_greedy_decode
constrained_jump_forward_decode = TARGET.constrained_jump_forward_decode


class TestConstrainedDecodingFSM(unittest.TestCase):
    VOCAB = ["{", "}", ":", ",", '"ok"', '"code"', "true", "false", "0", "1", "2", "JUNK", "<EOS>"]

    def test_masks_invalid_high_logit_tokens_and_guarantees_valid_json(self):
        adversarial_logits = []
        for _ in range(10):
            row = [0.1] * len(self.VOCAB)
            row[11] = 99.0  # JUNK would win without grammar mask
            row[6] = 2.0    # prefer 'true'
            row[10] = 3.0   # prefer '2'
            adversarial_logits.append(row)

        out_str = constrained_greedy_decode(self.VOCAB, adversarial_logits)
        parsed = json.loads(out_str)
        self.assertEqual(parsed, {"ok": True, "code": 2})

    def test_mask_sets_disallowed_tokens_to_neg_inf(self):
        vocab = ["{", "JUNK"]
        fsm = TinyJsonObjectFSM(vocab)
        masked = fsm.apply_logits_mask([-5.0, 10.0])
        self.assertEqual(masked[0], -5.0)
        self.assertTrue(math.isinf(masked[1]) and masked[1] < 0)

    def test_illegal_step_raises_value_error(self):
        fsm = TinyJsonObjectFSM(self.VOCAB)
        with self.assertRaises(ValueError):
            fsm.step(self.VOCAB.index("JUNK"))

    def test_jump_forward_skips_deterministic_chains_to_two_model_steps(self):
        # Only 2 branching decisions exist: BOOL ('false') and DIGIT ('0')!
        branch_logits = []
        row_bool = [-2.0] * len(self.VOCAB)
        row_bool[11] = 99.0  # JUNK must still be masked out
        row_bool[7] = -0.5   # 'false' > 'true' even with negative logits!
        branch_logits.append(row_bool)

        row_digit = [-2.0] * len(self.VOCAB)
        row_digit[11] = 99.0
        row_digit[8] = -0.1  # '0' wins
        branch_logits.append(row_digit)

        out_str, model_steps = constrained_jump_forward_decode(self.VOCAB, branch_logits)
        self.assertEqual(json.loads(out_str), {"ok": False, "code": 0})
        self.assertEqual(model_steps, 2)

    def test_negative_logits_still_select_valid_token_not_masked(self):
        rows = []
        for _ in range(10):
            row = [-10.0] * len(self.VOCAB)
            row[11] = -0.1  # JUNK has less-negative logit, MUST still be masked to -inf
            row[7] = -3.0   # false
            row[9] = -4.0   # 1
            rows.append(row)
        out_str = constrained_greedy_decode(self.VOCAB, rows)
        self.assertEqual(json.loads(out_str), {"ok": False, "code": 1})


if __name__ == "__main__":
    unittest.main()
