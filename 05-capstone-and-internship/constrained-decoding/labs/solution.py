"""Stage 5 Lab (Solution): Grammar-Constrained Decoding FSM + Jump-Forward."""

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
        self.state_masks: dict[str, list[bool]] = {}
        for st, edges in self.TRANSITIONS.items():
            allowed = set(edges.keys())
            self.state_masks[st] = [tok in allowed for tok in vocab]

    def apply_logits_mask(self, logits: list[float]) -> list[float]:
        if len(logits) != len(self.vocab):
            raise ValueError(f"Expected {len(self.vocab)} logits, got {len(logits)}")
        mask = self.state_masks[self.state]
        return [val if ok else -math.inf for val, ok in zip(logits, mask)]

    def step(self, token_id: int) -> str:
        if token_id < 0 or token_id >= len(self.vocab):
            raise ValueError(f"Token id {token_id} out of range")
        tok = self.vocab[token_id]
        edges = self.TRANSITIONS[self.state]
        if tok not in edges:
            raise ValueError(f"Illegal token {tok!r} in state {self.state}")
        self.state = edges[tok]
        return tok

    def jump_forward(self) -> list[str]:
        jumped: list[str] = []
        while self.state != "DONE":
            edges = self.TRANSITIONS[self.state]
            if len(edges) != 1:
                break
            tok, nxt = next(iter(edges.items()))
            if tok not in self.token_to_id:
                break
            jumped.append(tok)
            self.state = nxt
        return jumped


def constrained_greedy_decode(vocab: list[str], step_logits: list[list[float]]) -> str:
    fsm = TinyJsonObjectFSM(vocab)
    emitted: list[str] = []
    for raw_logits in step_logits:
        masked = fsm.apply_logits_mask(raw_logits)
        best_id = max(range(len(masked)), key=lambda i: masked[i])
        tok = fsm.step(best_id)
        if tok == "<EOS>":
            break
        emitted.append(tok)
    return "".join(emitted)


def constrained_jump_forward_decode(
    vocab: list[str], step_logits: list[list[float]]
) -> tuple[str, int]:
    fsm = TinyJsonObjectFSM(vocab)
    emitted: list[str] = []
    model_steps = 0
    logit_iter = iter(step_logits)
    while fsm.state != "DONE":
        emitted.extend(fsm.jump_forward())
        if fsm.state == "DONE":
            break
        raw_logits = next(logit_iter)
        masked = fsm.apply_logits_mask(raw_logits)
        best_id = max(range(len(masked)), key=lambda i: masked[i])
        tok = fsm.step(best_id)
        model_steps += 1
        if tok == "<EOS>":
            break
        emitted.append(tok)
    return "".join(emitted), model_steps
