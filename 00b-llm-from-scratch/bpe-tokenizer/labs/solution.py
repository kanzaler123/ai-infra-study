"""Reference Solution: Byte-Level BPE Tokenizer from Scratch."""

from __future__ import annotations


def get_pair_stats(ids: list[int]) -> dict[tuple[int, int], int]:
    """Count frequencies of all adjacent token ID pairs."""
    counts: dict[tuple[int, int], int] = {}
    for a, b in zip(ids, ids[1:]):
        pair = (a, b)
        counts[pair] = counts.get(pair, 0) + 1
    return counts


def merge_pair(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    """Replace all non-overlapping left-to-right occurrences of `pair` with `new_id`."""
    out: list[int] = []
    i = 0
    n = len(ids)
    p0, p1 = pair
    while i < n:
        if i + 1 < n and ids[i] == p0 and ids[i + 1] == p1:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


class ByteLevelBPE:
    """UTF-8 Byte-Level Byte Pair Encoding tokenizer."""

    def __init__(self) -> None:
        self.merges: dict[tuple[int, int], int] = {}
        self.vocab: dict[int, bytes] = {i: bytes([i]) for i in range(256)}

    def train(self, text: str, vocab_size: int) -> None:
        """Train BPE merge rules up to `vocab_size` (>= 256)."""
        if vocab_size < 256:
            raise ValueError(f"vocab_size must be >= 256, got {vocab_size}.")
        self.merges = {}
        self.vocab = {i: bytes([i]) for i in range(256)}

        ids = list(text.encode("utf-8"))
        num_merges = vocab_size - 256
        for step in range(num_merges):
            if len(ids) < 2:
                break
            stats = get_pair_stats(ids)
            if not stats:
                break
            best_pair = min(stats.items(), key=lambda kv: (-kv[1], kv[0]))[0]
            new_id = 256 + step
            ids = merge_pair(ids, best_pair, new_id)
            self.merges[best_pair] = new_id
            self.vocab[new_id] = self.vocab[best_pair[0]] + self.vocab[best_pair[1]]

    def encode(self, text: str) -> list[int]:
        """Encode `text` by repeatedly applying the lowest-rank eligible merge."""
        ids = list(text.encode("utf-8"))
        while len(ids) >= 2:
            stats = get_pair_stats(ids)
            best_pair = min(stats, key=lambda p: self.merges.get(p, float("inf")))
            if best_pair not in self.merges:
                break
            ids = merge_pair(ids, best_pair, self.merges[best_pair])
        return ids

    def decode(self, ids: list[int]) -> str:
        """Concatenate byte chunks for all token IDs and decode as UTF-8."""
        raw = b"".join(self.vocab[i] for i in ids)
        return raw.decode("utf-8", errors="replace")
