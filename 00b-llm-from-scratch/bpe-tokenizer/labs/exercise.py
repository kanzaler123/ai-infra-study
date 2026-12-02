"""Kata Exercise: Byte-Level BPE Tokenizer from Scratch.

Implement UTF-8 byte-level BPE training, rank-ordered encoding, and lossless decoding
using only the Python standard library.
Run verification from workspace root:
    python scripts/run-labs.py --node bpe-tokenizer
"""

from __future__ import annotations


def get_pair_stats(ids: list[int]) -> dict[tuple[int, int], int]:
    """Count frequencies of all adjacent token ID pairs (ids[i], ids[i+1])."""
    # TODO(Kata): Return dict mapping each adjacent (a, b) pair to its count
    raise NotImplementedError("Implement get_pair_stats(ids) in exercise.py")


def merge_pair(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    """Replace all non-overlapping left-to-right occurrences of `pair` with `new_id`."""
    # TODO(Kata): Scan left-to-right; advance by 2 on match, else 1
    raise NotImplementedError("Implement merge_pair(ids, pair, new_id) in exercise.py")


class ByteLevelBPE:
    """UTF-8 Byte-Level Byte Pair Encoding tokenizer (zero <UNK>, lossless round-trip)."""

    def __init__(self) -> None:
        self.merges: dict[tuple[int, int], int] = {}
        self.vocab: dict[int, bytes] = {i: bytes([i]) for i in range(256)}

    def train(self, text: str, vocab_size: int) -> None:
        """Train BPE merge rules on `text` up to `vocab_size` (>= 256).

        Tie-breaking rule: pick highest frequency, breaking ties by smallest pair tuple.
        """
        # TODO(Kata): Reset merges/vocab, iteratively merge top pair up to vocab_size - 256 times
        raise NotImplementedError("Implement ByteLevelBPE.train in exercise.py")

    def encode(self, text: str) -> list[int]:
        """Encode `text` into token IDs by repeatedly applying the lowest-rank eligible merge."""
        # TODO(Kata): Convert UTF-8 bytes to ints and merge by lowest rank in self.merges
        raise NotImplementedError("Implement ByteLevelBPE.encode in exercise.py")

    def decode(self, ids: list[int]) -> str:
        """Decode token IDs back into a UTF-8 string (concatenate bytes before decoding)."""
        # TODO(Kata): Join self.vocab[i] bytes and decode UTF-8 with errors='replace'
        raise NotImplementedError("Implement ByteLevelBPE.decode in exercise.py")
