"""Unit tests for Stage 0B Node 6: mini-llm-train-gen."""

from __future__ import annotations

import importlib
import math
import os
import sys
import unittest
from pathlib import Path

import torch

torch.set_num_threads(1)

sys.path.insert(0, str(Path(__file__).resolve().parent))
target = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))


class TestMiniLLMTrainGen(unittest.TestCase):
    def test_cosine_lr_schedule_three_phases(self) -> None:
        max_lr, min_lr, warmup, max_steps = 1e-3, 1e-4, 10, 110
        self.assertAlmostEqual(target.cosine_lr_schedule(0, max_lr, min_lr, warmup, max_steps), 0.0, places=9)
        self.assertAlmostEqual(target.cosine_lr_schedule(5, max_lr, min_lr, warmup, max_steps), 0.5 * max_lr, places=9)
        self.assertAlmostEqual(target.cosine_lr_schedule(10, max_lr, min_lr, warmup, max_steps), max_lr, places=9)
        # Cosine midpoint at step = 60 -> exact average of max_lr and min_lr
        self.assertAlmostEqual(
            target.cosine_lr_schedule(60, max_lr, min_lr, warmup, max_steps),
            0.5 * (max_lr + min_lr),
            places=9,
        )
        self.assertAlmostEqual(target.cosine_lr_schedule(110, max_lr, min_lr, warmup, max_steps), min_lr, places=9)
        self.assertAlmostEqual(target.cosine_lr_schedule(200, max_lr, min_lr, warmup, max_steps), min_lr, places=9)

    def test_clip_grad_norm_from_scratch(self) -> None:
        p1 = torch.nn.Parameter(torch.zeros(3))
        p2 = torch.nn.Parameter(torch.zeros(2))
        p1.grad = torch.tensor([3.0, 4.0, 0.0])  # norm^2 = 25
        p2.grad = torch.tensor([0.0, 12.0])  # total norm = sqrt(25 + 144) = 13.0

        pre_norm = target.clip_grad_norm_([p1, p2], max_norm=2.6, eps=1e-6)
        self.assertAlmostEqual(pre_norm, 13.0, places=5)

        post_norm = math.sqrt(p1.grad.pow(2).sum().item() + p2.grad.pow(2).sum().item())
        self.assertAlmostEqual(post_norm, 2.6, places=4)

        # Should not scale when below max_norm
        p3 = torch.nn.Parameter(torch.zeros(2))
        p3.grad = torch.tensor([0.3, 0.4])
        norm3 = target.clip_grad_norm_([p3], max_norm=1.0)
        self.assertAlmostEqual(norm3, 0.5, places=5)
        self.assertTrue(torch.allclose(p3.grad, torch.tensor([0.3, 0.4])))

    def test_sampling_greedy_topk_topp_and_validation(self) -> None:
        logits = torch.tensor([4.0, 3.0, 0.5, -2.0, -5.0])
        with self.assertRaises(ValueError):
            target.sample_next_token(logits, temperature=-0.1)

        # Greedy (temperature=0.0) must never divide by zero and always return index 0
        for _ in range(5):
            self.assertEqual(target.sample_next_token(logits, temperature=0.0), 0)

        # Top-k=2 must only sample from {0, 1}
        gen = torch.Generator().manual_seed(123)
        topk_samples = {target.sample_next_token(logits, temperature=1.5, top_k=2, generator=gen) for _ in range(60)}
        self.assertTrue(topk_samples.issubset({0, 1}))
        self.assertEqual(topk_samples, {0, 1})

        # Top-p=0.55 on probs where p[0] > 0.70 must keep only token 0
        gen2 = torch.Generator().manual_seed(456)
        topp_samples = {target.sample_next_token(logits, temperature=1.0, top_p=0.55, generator=gen2) for _ in range(30)}
        self.assertEqual(topp_samples, {0})

    def test_mini_lm_training_converges_on_structured_corpus(self) -> None:
        corpus = "red blue green yellow. " * 25
        res = target.train_mini_lm(
            corpus,
            steps=100,
            seq_len=16,
            batch_size=12,
            d_model=32,
            n_heads=4,
            n_layers=2,
            max_lr=6e-3,
            seed=42,
        )
        self.assertEqual(len(res["loss_history"]), 100)
        self.assertLess(res["final_loss"], res["initial_loss"] * 0.35)
        self.assertLess(res["final_loss"], 0.6)

        # Greedy continuation should follow the learned pattern
        out = target.generate_text(
            res["model"], res["stoi"], res["itos"], prompt="red blue ", max_new_tokens=12, temperature=0.0
        )
        self.assertTrue(out.startswith("red blue green"))

    def test_bpe_and_modern_transformer_end_to_end(self) -> None:
        sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
        try:
            module = target.__name__
            stage = "00b-llm-from-scratch"
            bpe = importlib.import_module(f"{stage}.bpe-tokenizer.labs.{module}").ByteLevelBPE
            lm = importlib.import_module(f"{stage}.modern-transformer.labs.{module}").ModernTransformerLM
        finally:
            sys.path.pop(0)
        train = "red green blue red green blue. " * 12
        valid = "blue green red. 一个新句子"
        tok = bpe()
        torch.manual_seed(17)
        res = target.train_bpe_lm(tok, lm, train, valid, "red green blue. red green blue.",
                                  steps=40, seq_len=8, max_new_tokens=10)
        reference = bpe()
        reference.train(train, vocab_size=264)
        self.assertEqual(tok.merges, reference.merges)
        self.assertIsInstance(res["model"], lm)
        self.assertLess(sum(res["train_losses"][-5:]), sum(res["train_losses"][:5]))
        prefix = tok.encode("red green blue. red green blue.")
        self.assertEqual(res["generated_ids"][:len(prefix)], prefix)
        self.assertEqual(len(res["generated_ids"]), len(prefix) + 10)
        self.assertEqual(tok.decode(res["generated_ids"]), res["text"])
        ids = torch.tensor(tok.encode(valid))
        with torch.no_grad():
            nll = 0.0
            for i in range(len(ids) - 1):
                context = ids[i - i % 8:i + 1].unsqueeze(0)
                probs = res["model"](context)[0, -1].log_softmax(-1)
                nll -= probs[ids[i + 1]].item()
        self.assertAlmostEqual(res["validation_loss"], nll / (len(ids) - 1), places=4)

    def test_generate_text_crops_beyond_block_size(self) -> None:
        corpus = "abcde " * 20
        res = target.train_mini_lm(corpus, steps=20, seq_len=8, batch_size=8, d_model=16, n_heads=2, n_layers=1)
        # Prompt + max_new_tokens = 25 > block_size=8 -> must crop cleanly without error
        out = target.generate_text(
            res["model"],
            res["stoi"],
            res["itos"],
            prompt="abcde",
            max_new_tokens=20,
            temperature=0.8,
            top_k=3,
            top_p=0.9,
            seed=7,
        )
        self.assertEqual(len(out), 25)
        self.assertTrue(out.startswith("abcde"))


if __name__ == "__main__":
    unittest.main()
