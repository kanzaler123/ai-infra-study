import json
import math
import unittest

from starter import TinyJsonObjectFSM, constrained_greedy_decode


class TestConstrainedDecodingFSM(unittest.TestCase):
    def test_masks_invalid_high_logit_tokens_and_guarantees_valid_json(self):
        vocab = ["{", "}", ":", ",", '"ok"', '"code"', "true", "false", "0", "1", "2", "JUNK", "<EOS>"]
        # Adversarially give 'JUNK' (idx 11) the highest logit at every step!
        adversarial_logits = []
        for _ in range(10):
            row = [0.1] * len(vocab)
            row[11] = 99.0  # JUNK would win without grammar mask
            row[6] = 2.0    # prefer 'true' when allowed
            row[10] = 3.0   # prefer '2' when allowed
            adversarial_logits.append(row)

        out_str = constrained_greedy_decode(vocab, adversarial_logits)
        parsed = json.loads(out_str)
        self.assertEqual(parsed, {"ok": True, "code": 2})

    def test_mask_sets_disallowed_tokens_to_neg_inf(self):
        vocab = ["{", "JUNK"]
        fsm = TinyJsonObjectFSM(vocab)
        masked = fsm.apply_logits_mask([1.0, 10.0])
        self.assertEqual(masked[0], 1.0)
        self.assertTrue(math.isinf(masked[1]) and masked[1] < 0)


if __name__ == "__main__":
    unittest.main()
