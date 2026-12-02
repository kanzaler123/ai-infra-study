"""Fault-Injection Drill for mini-llm-train-gen.

Demonstrates two notorious LLM training & decoding bugs:
  1. Dividing logits / temperature when temperature == 0.0 causes ZeroDivisionError / NaN.
  2. Forgetting the +1 shift on targets (y = x identity leak) makes loss drop to ~0
     while autoregressive generation collapses into repeating the last prompt character.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F

torch.set_num_threads(1)
from solution import TinyCausalLM, generate_text, sample_next_token


def buggy_sample_divide_by_temp(logits: torch.Tensor, temperature: float) -> int:
    # BUG: no guard for temperature == 0.0
    scaled = logits / temperature
    probs = torch.softmax(scaled, dim=-1)
    return int(torch.multinomial(probs, num_samples=1).item())


def main() -> int:
    print("=== Bug 1: temperature=0.0 Division-by-Zero / NaN Crash ===")
    logits = torch.tensor([2.5, 1.0, -0.5])
    try:
        _ = buggy_sample_divide_by_temp(logits, temperature=0.0)
    except Exception as exc:
        print(f"  [BUGGY] logits / 0.0 -> {type(exc).__name__}: {exc}")
    ok_tok = sample_next_token(logits, temperature=0.0)
    print(f"  [FIXED] sample_next_token(temperature=0.0) -> deterministic argmax token={ok_tok}")

    print("\n=== Bug 2: Unshifted Targets (y = x Identity Leak) ===")
    torch.manual_seed(0)
    corpus = "alpha beta gamma. " * 20
    chars = sorted(set(corpus))
    stoi, itos = {c: i for i, c in enumerate(chars)}, {i: c for i, c in enumerate(chars)}
    data = torch.tensor([stoi[c] for c in corpus], dtype=torch.long)

    # Train a buggy model with y = x (NO +1 shift!)
    model_bug = TinyCausalLM(vocab_size=len(chars), d_model=24, n_heads=4, n_layers=1, block_size=12)
    opt = torch.optim.AdamW(model_bug.parameters(), lr=1e-2)
    for _ in range(60):
        ix = torch.randint(0, len(data) - 13, (12,))
        x = torch.stack([data[i : i + 12] for i in ix])
        y_bug = x  # BUG: forgot +1 shift!
        loss_bug = F.cross_entropy(model_bug(x).view(-1, len(chars)), y_bug.view(-1))
        opt.zero_grad(set_to_none=True)
        loss_bug.backward()
        opt.step()

    bug_gen = generate_text(model_bug, stoi, itos, prompt="alpha", max_new_tokens=12, temperature=0.0)
    print(
        f"  [BUGGY] y = x (no shift): final_loss={loss_bug.item():.4f} (looks great!) "
        f"| greedy generation={bug_gen!r} (repeats last char forever!)"
    )

    # Compare with properly shifted y = x[1:]
    torch.manual_seed(0)
    model_ok = TinyCausalLM(vocab_size=len(chars), d_model=24, n_heads=4, n_layers=1, block_size=12)
    opt_ok = torch.optim.AdamW(model_ok.parameters(), lr=1e-2)
    for _ in range(80):
        ix = torch.randint(0, len(data) - 13, (12,))
        x = torch.stack([data[i : i + 12] for i in ix])
        y_ok = torch.stack([data[i + 1 : i + 13] for i in ix])  # FIXED: +1 shift
        loss_ok = F.cross_entropy(model_ok(x).view(-1, len(chars)), y_ok.view(-1))
        opt_ok.zero_grad(set_to_none=True)
        loss_ok.backward()
        opt_ok.step()

    ok_gen = generate_text(model_ok, stoi, itos, prompt="alpha", max_new_tokens=12, temperature=0.0)
    print(
        f"  [FIXED] y = x[1:] shift : final_loss={loss_ok.item():.4f} "
        f"| greedy generation={ok_gen!r} (learns real continuation!)"
    )

    print("\n[DRILL OK] Observed temperature=0 division bug and identity-leak target shift bug.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
