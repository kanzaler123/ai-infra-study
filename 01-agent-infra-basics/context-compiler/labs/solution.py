"""Stage 1 Lab Reference Solution: Token-Budget ContextCompiler with Prefix Stability & Output Externalization."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


def approx_tokens(text: str) -> int:
    """Estimate token count conservatively (~4 chars per token, minimum 1)."""
    return max(1, (len(text) + 3) // 4)


@dataclass
class CompiledContext:
    messages: list[dict[str, str]]
    total_tokens: int
    prefix_hash: str
    artifact_store: dict[str, str]
    dropped_count: int = 0


class ContextCompiler:
    """Compile append-only message history into a budgeted, prefix-cache-stable prompt view."""

    def __init__(self, *, max_tokens: int = 400, externalize_threshold_chars: int = 240) -> None:
        self.max_tokens = max_tokens
        self.externalize_threshold_chars = externalize_threshold_chars
        self.artifact_store: dict[str, str] = {}

    def externalize_if_large(self, content: str) -> str:
        """Spill oversized tool content into artifact_store and return a compact deterministic handle."""
        if len(content) <= self.externalize_threshold_chars:
            return content
        handle = "art_" + hashlib.sha256(content.encode("utf-8")).hexdigest()[:10]
        self.artifact_store[handle] = content
        head = content[:80].replace("\n", " ")
        return f"[EXTERNALIZED handle={handle} chars={len(content)} preview='{head}...']"

    def read_artifact(self, handle: str, start: int = 0, length: int = 200) -> str:
        """Read a character slice from an externalized artifact handle safely."""
        if handle not in self.artifact_store:
            raise KeyError(f"Unknown artifact handle: {handle}")
        start = max(0, start)
        length = max(0, length)
        return self.artifact_store[handle][start : start + length]

    def compile(
        self,
        system_prompt: str,
        history: list[dict[str, str]],
        *,
        dynamic_footer: str | None = None,
    ) -> CompiledContext:
        # 1. Pin immutable static system prompt at index 0 for KV Prefix Cache stability
        pinned = [{"role": "system", "content": system_prompt}]
        prefix_hash = hashlib.sha256(system_prompt.encode("utf-8")).hexdigest()[:16]

        # 2. Externalize oversized tool outputs without mutating caller input
        processed: list[dict[str, str]] = []
        for msg in history:
            content = msg["content"]
            if msg.get("role") == "tool":
                content = self.externalize_if_large(content)
            processed.append({"role": msg["role"], "content": content})

        # 3. Reserve budget for pinned static prefix and optional tail dynamic footer
        used = approx_tokens(system_prompt)
        footer_msgs: list[dict[str, str]] = []
        if dynamic_footer:
            footer_cost = approx_tokens(dynamic_footer)
            if used + footer_cost <= self.max_tokens:
                footer_msgs.append({"role": "user", "content": dynamic_footer})
                used += footer_cost

        # 4. Keep as many most-recent turns as fit within max_tokens
        kept_rev: list[dict[str, str]] = []
        for msg in reversed(processed):
            cost = approx_tokens(msg["content"])
            if used + cost <= self.max_tokens:
                kept_rev.append(msg)
                used += cost
            else:
                break

        dropped_count = len(processed) - len(kept_rev)
        final_messages = pinned + list(reversed(kept_rev)) + footer_msgs
        return CompiledContext(
            messages=final_messages,
            total_tokens=used,
            prefix_hash=prefix_hash,
            artifact_store=dict(self.artifact_store),
            dropped_count=dropped_count,
        )
