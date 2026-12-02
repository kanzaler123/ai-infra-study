"""Stage 5 Lab (Exercise): Grammar-Constrained Decoding FSM + Jump-Forward.

Complete all TODO methods/functions below so `test_correctness.py` passes!
Run:
    python scripts/run-labs.py --node constrained-decoding
"""

from __future__ import annotations

import math


class TinyJsonObjectFSM:
    """Minimal deterministic FSM enforcing `{"ok": true|false, "code": <digit>}`."""

    TRANSITIONS: dict[str, dict[str, str]] = {
        "START": {"{": "KEY1"},
        "KEY1": {'"ok"': "COLON1"},
        "COLON1": {":": "BOOL"},
        "BOOL": {"true": "COMMA", "false": "COMMA"},
        "COMMA": {",": "KEY2"},
        "KEY2": {'"code"': "COLON2"},
        "COLON2": {":": "DIGIT"},
        "DIGIT": {"0": "END_BRACE", "1": "END_BRACE", "2": "END_BRACE"},
        "END_BRACE": {"}": "DONE"},
        "DONE": {"<EOS>": "DONE"},
    }

    def __init__(self, vocab: list[str]) -> None:
        self.vocab = vocab
        self.token_to_id = {tok: i for i, tok in enumerate(vocab)}
        self.state = "START"
        # TODO: precompile `self.state_masks: dict[str, list[bool]]`
        # Mapping each state name in `self.TRANSITIONS` to a boolean list of length `len(vocab)`
        # where mask[i] is True iff `vocab[i]` is an allowed outgoing token from that state.
        self.state_masks: dict[str, list[bool]] = {}
        raise NotImplementedError("TODO: precompile per-state vocab bitmasks in __init__")

    def apply_logits_mask(self, logits: list[float]) -> list[float]:
        """Mask out illegal tokens for the current state by setting them strictly to `-math.inf`.

        Raise `ValueError` if `len(logits) != len(self.vocab)`.
        """
        raise NotImplementedError("TODO: implement apply_logits_mask")

    def step(self, token_id: int) -> str:
        """Validate `vocab[token_id]` is legal in `self.state`, transition, and return the token.

        Raise `ValueError` if `token_id` is out of range or illegal in the current state.
        """
        raise NotImplementedError("TODO: implement FSM state transition step")

    def jump_forward(self) -> list[str]:
        """Fast-forward along deterministic single-edge transitions (SGLang Compressed FSM).

        Requirements:
        - While `self.state != "DONE"` and `len(self.TRANSITIONS[self.state]) == 1`:
          - Check that the single legal token exists in `self.token_to_id`; if not, stop.
          - Advance `self.state` and append the emitted token to the jumped list.
        - Return the list of deterministically jumped tokens (without invoking the model).
        """
        raise NotImplementedError("TODO: implement deterministic jump_forward fast-forwarding")


def constrained_greedy_decode(vocab: list[str], step_logits: list[list[float]]) -> str:
    """Decode step-by-step using `TinyJsonObjectFSM`, selecting argmax after masking.

    Stop when `<EOS>` is emitted (do not append `<EOS>` to the output string).
    """
    raise NotImplementedError("TODO: implement constrained_greedy_decode")


def constrained_jump_forward_decode(
    vocab: list[str], step_logits: list[list[float]]
) -> tuple[str, int]:
    """Decode using `jump_forward()` before each branching model step.

    Requirements:
    - Maintain `emitted: list[str]`, `model_steps = 0`, and `logit_iter = iter(step_logits)`.
    - Loop until `fsm.state == "DONE"`:
      1. First call `emitted.extend(fsm.jump_forward())`.
      2. If `fsm.state == "DONE"`, break (no extra model step needed!).
      3. Pull the next raw logits row from `logit_iter`, mask with `fsm.apply_logits_mask`,
         pick argmax `best_id`, advance with `fsm.step(best_id)`, increment `model_steps`,
         and append token unless it is `<EOS>`.
    - Return `("".join(emitted), model_steps)`.
    """
    raise NotImplementedError("TODO: implement constrained_jump_forward_decode")
