"""Stage 1 Kata Exercise: Token-Budget ContextCompiler with Prefix Stability & Output Externalization.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node context-compiler
"""

from __future__ import annotations

from dataclasses import dataclass


def approx_tokens(text: str) -> int:
    """Estimate token count conservatively (~4 chars per token, minimum 1)."""
    # TODO(Kata): Return max(1, (len(text) + 3) // 4).
    raise NotImplementedError("TODO(Kata): implement approx_tokens")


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
        """If len(content) > externalize_threshold_chars, store full content under a deterministic
        handle 'art_<10-char-sha256>' in self.artifact_store and return a compact preview containing
        the handle; otherwise return content unchanged.
        """
        # TODO(Kata): Implement oversized output externalization.
        raise NotImplementedError("TODO(Kata): implement ContextCompiler.externalize_if_large")

    def read_artifact(self, handle: str, start: int = 0, length: int = 200) -> str:
        """Return a slice [start : start + length] of the stored artifact or raise KeyError if missing."""
        # TODO(Kata): Implement slice lookup from self.artifact_store.
        raise NotImplementedError("TODO(Kata): implement ContextCompiler.read_artifact")

    def compile(
        self,
        system_prompt: str,
        history: list[dict[str, str]],
        *,
        dynamic_footer: str | None = None,
    ) -> CompiledContext:
        """Compile immutable history into CompiledContext without mutating caller's history list.

        Requirements:
        1. Pin static system_prompt at messages[0] and compute 16-hex-char sha256 prefix_hash.
        2. Externalize oversized role=='tool' messages via externalize_if_large().
        3. Place dynamic_footer (if provided) at the TAIL so static prefix stays 100% cache-stable.
        4. Keep most recent turns fitting within self.max_tokens and report accurate dropped_count.
        """
        # TODO(Kata): Implement budgeted, prefix-stable context compilation.
        raise NotImplementedError("TODO(Kata): implement ContextCompiler.compile")
