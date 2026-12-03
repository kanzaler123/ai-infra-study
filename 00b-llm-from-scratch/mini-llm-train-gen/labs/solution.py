"""Reference Solution: Mini-LLM Training Loop, LR Schedule, Grad Clipping & Sampling."""

from __future__ import annotations

import math
from typing import Iterable

import torch
import torch.nn as nn
import torch.nn.functional as F


class _TinyBlock(nn.Module):
    """Compact Pre-Norm causal Transformer block."""

    def __init__(self, d_model: int, n_heads: int) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads
        self.ln1 = nn.LayerNorm(d_model)
        self.qkv = nn.Linear(d_model, 3 * d_model, bias=False)
        self.proj = nn.Linear(d_model, d_model, bias=False)
        self.ln2 = nn.LayerNorm(d_model)
        self.mlp = nn.Sequential(
            nn.Linear(d_model, 4 * d_model, bias=False),
            nn.GELU(),
            nn.Linear(4 * d_model, d_model, bias=False),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        bsz, seq_len, dim = x.shape
        h = self.ln1(x)
        q, k, v = self.qkv(h).chunk(3, dim=-1)
        q = q.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        k = k.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        v = v.view(bsz, seq_len, self.n_heads, self.head_dim).transpose(1, 2)
        scores = (q @ k.transpose(-2, -1)) / math.sqrt(self.head_dim)
        mask = torch.triu(torch.ones((seq_len, seq_len), device=x.device, dtype=torch.bool), diagonal=1)
        attn = torch.softmax(scores.masked_fill(mask, float("-inf")), dim=-1)
        out = (attn @ v).transpose(1, 2).contiguous().view(bsz, seq_len, dim)
        x = x + self.proj(out)
        x = x + self.mlp(self.ln2(x))
        return x


class TinyCausalLM(nn.Module):
    """Self-contained tiny causal LM for fast Tier-0 CPU training & generation."""

    def __init__(
        self,
        vocab_size: int,
        d_model: int = 32,
        n_heads: int = 4,
        n_layers: int = 2,
        block_size: int = 16,
    ) -> None:
        super().__init__()
        self.vocab_size = vocab_size
        self.block_size = block_size
        self.tok_emb = nn.Embedding(vocab_size, d_model)
        self.pos_emb = nn.Embedding(block_size, d_model)
        self.blocks = nn.ModuleList([_TinyBlock(d_model, n_heads) for _ in range(n_layers)])
        self.ln_f = nn.LayerNorm(d_model)
        self.lm_head = nn.Linear(d_model, vocab_size, bias=False)
        self.lm_head.weight = self.tok_emb.weight

    def forward(self, idx: torch.Tensor) -> torch.Tensor:
        _, seq_len = idx.shape
        if seq_len > self.block_size:
            raise ValueError(f"Sequence length {seq_len} exceeds block_size {self.block_size}.")
        pos = torch.arange(seq_len, device=idx.device)
        x = self.tok_emb(idx) + self.pos_emb(pos)
        for block in self.blocks:
            x = block(x)
        return self.lm_head(self.ln_f(x))


def cosine_lr_schedule(
    step: int,
    max_lr: float,
    min_lr: float,
    warmup_steps: int,
    max_steps: int,
) -> float:
    """Linear warmup -> cosine decay -> min_lr floor."""
    if warmup_steps > 0 and step < warmup_steps:
        return max_lr * (step / warmup_steps)
    if step >= max_steps or max_steps <= warmup_steps:
        return min_lr
    progress = (step - warmup_steps) / (max_steps - warmup_steps)
    coeff = 0.5 * (1.0 + math.cos(math.pi * progress))
    return min_lr + coeff * (max_lr - min_lr)


def clip_grad_norm_(
    parameters: Iterable[torch.nn.Parameter],
    max_norm: float,
    eps: float = 1e-6,
) -> float:
    """Clip global L2 norm of gradients in-place and return pre-clip norm."""
    grads = [p.grad for p in parameters if p.grad is not None]
    if not grads:
        return 0.0
    total_sq = sum(g.detach().float().pow(2).sum().item() for g in grads)
    total_norm = math.sqrt(total_sq)
    if total_norm > max_norm:
        scale = max_norm / (total_norm + eps)
        for g in grads:
            g.mul_(scale)
    return total_norm


def sample_next_token(
    logits: torch.Tensor,
    temperature: float = 1.0,
    top_k: int | None = None,
    top_p: float | None = None,
    generator: torch.Generator | None = None,
) -> int:
    """Sample a single token ID using greedy (T=0), temperature, top-k, and/or top-p."""
    if logits.ndim != 1:
        raise ValueError(f"logits must be 1D, got shape {tuple(logits.shape)}.")
    if temperature < 0.0:
        raise ValueError(f"temperature must be >= 0.0, got {temperature}.")
    if top_k is not None and top_k < 1:
        raise ValueError(f"top_k must be >= 1, got {top_k}.")
    if top_p is not None and not (0.0 < top_p <= 1.0):
        raise ValueError(f"top_p must be in (0, 1], got {top_p}.")

    if temperature == 0.0:
        return int(torch.argmax(logits).item())

    scaled = logits.detach().float() / temperature

    if top_k is not None and top_k < scaled.numel():
        kth_val = torch.topk(scaled, top_k).values[-1]
        scaled = scaled.masked_fill(scaled < kth_val, float("-inf"))

    if top_p is not None and top_p < 1.0:
        sorted_logits, sorted_indices = torch.sort(scaled, descending=True)
        sorted_probs = torch.softmax(sorted_logits, dim=-1)
        cum_probs = torch.cumsum(sorted_probs, dim=-1)
        remove_mask = (cum_probs - sorted_probs) >= top_p
        remove_mask[0] = False
        sorted_logits = sorted_logits.masked_fill(remove_mask, float("-inf"))
        probs = torch.softmax(sorted_logits, dim=-1)
        sampled_sorted_pos = int(torch.multinomial(probs, num_samples=1, generator=generator).item())
        return int(sorted_indices[sampled_sorted_pos].item())

    probs = torch.softmax(scaled, dim=-1)
    return int(torch.multinomial(probs, num_samples=1, generator=generator).item())


def train_mini_lm(
    corpus: str,
    steps: int = 120,
    seq_len: int = 16,
    batch_size: int = 12,
    d_model: int = 32,
    n_heads: int = 4,
    n_layers: int = 2,
    max_lr: float = 5e-3,
    seed: int = 42,
) -> dict:
    """Train TinyCausalLM end-to-end on CPU with AdamW, cosine LR, and gradient clipping."""
    if len(corpus) <= seq_len + 1:
        raise ValueError("corpus must be longer than seq_len + 1.")
    torch.manual_seed(seed)
    gen = torch.Generator().manual_seed(seed)

    chars = sorted(set(corpus))
    stoi = {ch: i for i, ch in enumerate(chars)}
    itos = {i: ch for i, ch in enumerate(chars)}
    data = torch.tensor([stoi[ch] for ch in corpus], dtype=torch.long)

    model = TinyCausalLM(
        vocab_size=len(chars),
        d_model=d_model,
        n_heads=n_heads,
        n_layers=n_layers,
        block_size=seq_len,
    )

    decay_params = [p for p in model.parameters() if p.requires_grad and p.dim() >= 2]
    no_decay_params = [p for p in model.parameters() if p.requires_grad and p.dim() < 2]
    optimizer = torch.optim.AdamW(
        [
            {"params": decay_params, "weight_decay": 0.01},
            {"params": no_decay_params, "weight_decay": 0.0},
        ],
        lr=max_lr,
        betas=(0.9, 0.95),
    )

    warmup_steps = max(1, steps // 10)
    min_lr = max_lr * 0.1
    loss_history: list[float] = []

    model.train()
    for step in range(steps):
        lr = cosine_lr_schedule(step + 1, max_lr=max_lr, min_lr=min_lr, warmup_steps=warmup_steps, max_steps=steps)
        for pg in optimizer.param_groups:
            pg["lr"] = lr

        ix = torch.randint(0, len(data) - seq_len - 1, (batch_size,), generator=gen)
        x = torch.stack([data[i : i + seq_len] for i in ix])
        y = torch.stack([data[i + 1 : i + seq_len + 1] for i in ix])

        logits = model(x)
        loss = F.cross_entropy(logits.view(-1, model.vocab_size), y.view(-1))

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        loss_history.append(float(loss.item()))

    return {
        "model": model,
        "stoi": stoi,
        "itos": itos,
        "loss_history": loss_history,
        "initial_loss": loss_history[0],
        "final_loss": loss_history[-1],
    }


def generate_text(
    model: TinyCausalLM,
    stoi: dict[str, int],
    itos: dict[int, str],
    prompt: str,
    max_new_tokens: int,
    temperature: float = 0.8,
    top_k: int | None = None,
    top_p: float | None = None,
    seed: int = 42,
) -> str:
    """Autoregressively generate text from `prompt`, cropping to `model.block_size`."""
    if not prompt:
        raise ValueError("prompt must be non-empty.")
    model.eval()
    gen = torch.Generator().manual_seed(seed)
    tokens = [stoi[ch] for ch in prompt]

    with torch.inference_mode():
        for _ in range(max_new_tokens):
            ctx = tokens[-model.block_size :]
            idx = torch.tensor([ctx], dtype=torch.long)
            logits = model(idx)[0, -1, :]
            next_id = sample_next_token(
                logits,
                temperature=temperature,
                top_k=top_k,
                top_p=top_p,
                generator=gen,
            )
            tokens.append(next_id)

    return "".join(itos[i] for i in tokens)


def train_bpe_lm(tokenizer, model_type, train_text, valid_text, prompt, *,
                 steps=30, seq_len=12, max_new_tokens=6):
    """Train and evaluate a small causal LM using the preceding lessons' components."""
    if steps < 1 or seq_len < 1 or max_new_tokens < 0:
        raise ValueError("Invalid training or generation length")
    tokenizer.train(train_text, vocab_size=264)
    train_ids = torch.tensor(tokenizer.encode(train_text), dtype=torch.long)
    valid_ids = torch.tensor(tokenizer.encode(valid_text), dtype=torch.long)
    generated = tokenizer.encode(prompt)
    if len(train_ids) <= seq_len or len(valid_ids) < 2 or not generated:
        raise ValueError("Need a training window, a validation target, and a prompt")
    model = model_type(vocab_size=len(tokenizer.vocab), d_model=24, n_layers=1,
                       n_heads=4, n_kv_heads=2, max_seq_len=seq_len)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.005)
    losses = []
    for _ in range(steps):
        starts = torch.randint(len(train_ids) - seq_len, (4,))
        indices = starts[:, None] + torch.arange(seq_len)
        logits = model(train_ids[indices])
        loss = F.cross_entropy(logits.flatten(0, 1), train_ids[indices + 1].flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        losses.append(loss.item())

    model.eval()
    with torch.inference_mode():
        total_nll = 0.0
        for start in range(0, len(valid_ids) - 1, seq_len):
            window = valid_ids[start:start + seq_len + 1]
            logits = model(window[:-1].unsqueeze(0))[0]
            total_nll += F.cross_entropy(logits, window[1:], reduction="sum").item()
        for _ in range(max_new_tokens):
            context = torch.tensor(generated[-seq_len:]).unsqueeze(0)
            generated.append(sample_next_token(model(context)[0, -1], temperature=0.0))
    return {"model": model, "train_losses": losses, "validation_loss": total_nll / (len(valid_ids) - 1),
            "generated_ids": generated, "text": tokenizer.decode(generated)}
