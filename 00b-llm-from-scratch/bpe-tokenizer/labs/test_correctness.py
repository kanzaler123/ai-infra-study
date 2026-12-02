"""Unit tests for Stage 0B Node 3: bpe-tokenizer."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
target = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestBPETokenizer(unittest.TestCase):
    def test_merge_pair_handles_overlapping_runs(self) -> None:
        self.assertEqual(target.merge_pair([5, 5, 5], (5, 5), 256), [256, 5])
        self.assertEqual(target.merge_pair([5, 5, 5, 5], (5, 5), 256), [256, 256])
        self.assertEqual(target.merge_pair([1, 2, 3, 2, 3, 4], (2, 3), 257), [1, 257, 257, 4])

    def test_train_compresses_corpus_and_respects_vocab_limit(self) -> None:
        corpus = "low lower lowest newer wider " * 15 + "注意力机制 注意力机制 " * 10
        tok = target.ByteLevelBPE()
        tok.train(corpus, vocab_size=285)
        self.assertLessEqual(len(tok.vocab), 285)
        self.assertGreater(len(tok.merges), 0)

        encoded = tok.encode(corpus)
        raw_byte_len = len(corpus.encode("utf-8"))
        self.assertLess(len(encoded), raw_byte_len * 0.6)
        self.assertEqual(tok.decode(encoded), corpus)

    def test_lossless_roundtrip_ascii_cjk_and_unseen_emoji(self) -> None:
        tok = target.ByteLevelBPE()
        tok.train("hello world transformer bpe tokenizer " * 10, vocab_size=276)
        samples = [
            "hello transformer!",
            "注意力机制从零实现：中文多字节测试",
            "Mixed 代码 def foo(x): return x + 1 🚀🔥✨",
        ]
        for s in samples:
            ids = tok.encode(s)
            self.assertEqual(tok.decode(ids), s)

    def test_encode_strictly_follows_merge_rank_priority(self) -> None:
        # Construct explicit merge hierarchy:
        #   rank 256: ('b', 'c') -> 256
        #   rank 257: ('a', 'b') -> 257
        #   rank 258: ('a', 256) -> 258 ("abc")
        # Correct rank-ordered encoding on "abc" merges ('b','c') FIRST -> [258].
        tok = target.ByteLevelBPE()
        a, b, c = ord("a"), ord("b"), ord("c")
        tok.merges = {(b, c): 256, (a, b): 257, (a, 256): 258}
        tok.vocab[256] = b"bc"
        tok.vocab[257] = b"ab"
        tok.vocab[258] = b"abc"

        ids = tok.encode("abc")
        self.assertEqual(ids, [258])
        self.assertEqual(tok.decode(ids), "abc")

    def test_edge_cases_and_validation(self) -> None:
        tok = target.ByteLevelBPE()
        with self.assertRaises(ValueError):
            tok.train("abc", vocab_size=200)

        tok.train("abc", vocab_size=256)
        self.assertEqual(len(tok.merges), 0)
        self.assertEqual(tok.encode(""), [])
        self.assertEqual(tok.decode([]), "")
        self.assertEqual(tok.decode(tok.encode("X")), "X")


if __name__ == "__main__":
    unittest.main()
