"""Stage 1 Lab: Token-Budget ContextCompiler with Prefix Stability & Output Externalization."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


def approx_tokens(text: str) -> int:
    return max(1, (len(text) + 3) // 4)


@dataclass
class CompiledContext:
    messages: list[dict[str, str]]
    total_tokens: int
    prefix_hash: str
    artifact_store: dict[str, str]


class ContextCompiler:
    def __init__(self, *, max_tokens: int = 400, externalize_threshold_chars: int = 240) -> None:
        self.max_tokens = max_tokens
        self.externalize_threshold_chars = externalize_threshold_chars
        self.artifact_store: dict[str, str] = {}

    def _externalize_if_large(self, content: str) -> str:
        if len(content) <= self.externalize_threshold_chars:
            return content
        handle = "art_" + hashlib.sha256(content.encode("utf-8")).hexdigest()[:10]
        self.artifact_store[handle] = content
        head = content[:80].replace("\n", " ")
        return f"[EXTERNALIZED handle={handle} chars={len(content)} preview='{head}...']"

    def compile(self, system_prompt: str, history: list[dict[str, str]]) -> CompiledContext:
        # 1. Immutable static system prompt pinned at index 0 for KV Prefix Cache stability
        pinned = [{"role": "system", "content": system_prompt}]
        prefix_hash = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:16]

        # 2. Externalize oversized tool outputs without mutating caller input
        processed: list[dict[str, str]] = []
        for msg in history:
            content = msg["content"]
            if msg.get("role") == "tool":
                content = self._externalize_if_large(content)
            processed.append({"role": msg["role"], "content": content})

        # 3. Enforce token budget keeping pinned prefix + most recent turns
        used = approx_tokens(system_prompt)
        kept_rev: list[dict[str, str]] = []
        for msg in reversed(processed):
            cost = approx_tokens(msg["content"])
            if used + cost <= self.max_tokens:
                kept_rev.append(msg)
                used += cost
            else:
                break

        final_messages = pinned + list(reversed(kept_rev))
        return CompiledContext(
            messages=final_messages,
            total_tokens=used,
            prefix_hash=prefix_hash,
            artifact_store=dict(self.artifact_store),
        )
