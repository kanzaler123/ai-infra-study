"""Stage 5 Fault-Injection Drills (`constrained-decoding`).

Demonstrates 3 real Constrained Decoding production failure modes against `solution.py`:
  1. Unconstrained greedy decoding under adversarial logit emits broken JSON (`JUNK...`).
  2. Masking illegal logits to `0.0` instead of `-math.inf` fails whenever all legal logits are negative!
  3. Step count comparison: normal decoding (10 GPU forwards) vs Jump-Forward (2 GPU forwards).
"""

from __future__ import annotations

import json
from solution import (
    TinyJsonObjectFSM,
    constrained_greedy_decode,
    constrained_jump_forward_decode,
)

VOCAB = ["{", "}", ":", ",", '"ok"', '"code"', "true", "false", "0", "1", "2", "JUNK", "<EOS>"]


def drill_1_unconstrained_hallucination() -> None:
    row = [0.1] * len(VOCAB)
    row[11] = 99.0  # JUNK
    row[6] = 2.0
    row[10] = 3.0
    unconstrained = "".join(VOCAB[max(range(len(row)), key=lambda i: row[i])] for _ in range(5))
    failed_parse = False
    try:
        json.loads(unconstrained)
    except json.JSONDecodeError:
        failed_parse = True
    assert failed_parse
    constrained = constrained_greedy_decode(VOCAB, [row] * 10)
    assert json.loads(constrained) == {"ok": True, "code": 2}
    print(f"[BUG 1 REPRODUCED] Unconstrained -> {unconstrained!r} (JSONDecodeError); Constrained -> {constrained}")


def drill_2_zero_mask_breaks_negative_logits() -> None:
    fsm = TinyJsonObjectFSM(VOCAB)
    logits = [-5.0] * len(VOCAB)
    logits[0] = -2.0  # legal '{' has negative logit
    # Buggy mask sets illegal tokens to 0.0 instead of -inf!
    buggy_masked = [val if ok else 0.0 for val, ok in zip(logits, fsm.state_masks["START"])]
    buggy_pick = VOCAB[max(range(len(buggy_masked)), key=lambda i: buggy_masked[i])]
    good_masked = fsm.apply_logits_mask(logits)
    good_pick = VOCAB[max(range(len(good_masked)), key=lambda i: good_masked[i])]
    assert buggy_pick != "{" and good_pick == "{"
    print(
        f"[BUG 2 REPRODUCED] Zero-mask bug on negative logits picked illegal {buggy_pick!r} (0.0 > -2.0); "
        f"-inf mask correctly picked {good_pick!r}"
    )


def drill_3_jump_forward_speedup() -> None:
    row = [-1.0] * len(VOCAB)
    row[11] = 50.0
    row[6] = 2.0
    row[10] = 3.0
    out_normal = constrained_greedy_decode(VOCAB, [row] * 10)
    out_jf, jf_steps = constrained_jump_forward_decode(VOCAB, [row, row])
    assert out_normal == out_jf and jf_steps == 2
    print(f"[INFO DRILL 3] Jump-Forward produced identical JSON {out_jf} in {jf_steps} GPU steps (vs 10 normal steps, 5.0x fewer forwards)")


if __name__ == "__main__":
    drill_1_unconstrained_hallucination()
    drill_2_zero_mask_breaks_negative_logits()
    drill_3_jump_forward_speedup()
    print("All 3 Constrained Decoding fault-injection drills verified.")
