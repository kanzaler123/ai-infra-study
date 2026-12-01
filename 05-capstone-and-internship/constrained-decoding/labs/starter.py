"""Stage 5 Lab: Minimal Grammar-Constrained Decoding FSM LogitsProcessor."""

from __future__ import annotations

import json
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
        # Precompile per-state allowed token masks (mirrors XGrammar offline vocab preprocessing!)
        self.state_masks: dict[str, list[bool]] = {}
        for st, edges in self.TRANSITIONS.items():
            allowed = set(edges.keys())
            self.state_masks[st] = [tok in allowed for tok in vocab]

    def apply_logits_mask(self, logits: list[float]) -> list[float]:
        mask = self.state_masks[self.state]
        return [val if ok else -math.inf for val, ok in zip(logits, mask)]

    def step(self, token_id: int) -> str:
        tok = self.vocab[token_id]
        edges = self.TRANSITIONS[self.state]
        if tok not in edges:
            raise ValueError(f"Illegal token {tok!r} in state {self.state}")
        self.state = edges[tok]
        return tok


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
