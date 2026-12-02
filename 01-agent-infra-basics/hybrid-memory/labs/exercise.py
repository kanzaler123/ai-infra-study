"""Stage 1 Kata Exercise: SQLite FTS5 + Pure-Python Cosine Vector + RRF Hybrid Memory & Recall@K.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node hybrid-memory
"""

from __future__ import annotations

import hashlib
import math
import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Callable, Sequence


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Compute cosine similarity between two equal-length vectors (0.0 if either norm is 0; raise ValueError on mismatch)."""
    # TODO(Kata): Implement pure-Python cosine similarity without third-party libraries.
    raise NotImplementedError("TODO(Kata): implement cosine_similarity")


def default_embed(text: str, dim: int = 128) -> list[float]:
    """Deterministic zero-dependency hash embedding (already provided as baseline feature encoder)."""
    vec = [0.0] * dim
    norm = re.sub(r"\s+", " ", text.lower()).strip()
    features: list[str] = re.findall(r"[a-z0-9_]+|[\u4e00-\u9fff]", norm)
    if len(norm) >= 3:
        features.extend(norm[i : i + 3] for i in range(len(norm) - 2))
    if not features:
        features = [norm]
    for feat in features:
        idx = int.from_bytes(hashlib.blake2b(feat.encode("utf-8"), digest_size=4).digest(), "little") % dim
        vec[idx] += 1.0
    mag = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / mag for v in vec]


def rrf_fuse(
    bm25_ids: Sequence[str],
    dense_ids: Sequence[str],
    *,
    k: int = 60,
) -> list[tuple[str, float]]:
    """Fuse two ranked doc_id lists using Reciprocal Rank Fusion: score(d) = sum_i 1 / (k + rank_i(d)).

    Return list of (doc_id, score) sorted descending by score (tie-break ascending by doc_id).
    """
    # TODO(Kata): Implement RRF fusion.
    raise NotImplementedError("TODO(Kata): implement rrf_fuse")


def evaluate_recall_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    """Return Recall@K = |retrieved[:k] ∩ relevant| / |relevant| (0.0 if k <= 0 or relevant is empty)."""
    # TODO(Kata): Implement Recall@K metric calculation.
    raise NotImplementedError("TODO(Kata): implement evaluate_recall_at_k")


@dataclass(frozen=True)
class SearchHit:
    doc_id: str
    title: str
    text: str
    rrf_score: float
    bm25_rank: int | None
    dense_rank: int | None


class HybridMemoryEngine:
    """SQLite FTS5 (BM25) + Pure-Python Cosine Vector + RRF hybrid memory with superseding governance."""

    def __init__(
        self,
        db_path: str = ":memory:",
        *,
        embed_fn: Callable[[str], list[float]] = default_embed,
        rrf_k: int = 60,
    ) -> None:
        self.conn = sqlite3.connect(db_path)
        self.embed_fn = embed_fn
        self.rrf_k = rrf_k
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS docs (
                doc_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                text TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                superseded_by TEXT
            );
            CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(
                doc_id UNINDEXED,
                indexed_tokens,
                tokenize='unicode61'
            );
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "HybridMemoryEngine":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def upsert(
        self,
        doc_id: str,
        text: str,
        *,
        title: str = "",
        supersedes_id: str | None = None,
    ) -> None:
        """Insert/replace document in both docs and docs_fts. If supersedes_id is given,
        mark the old doc inactive (active=0, superseded_by=doc_id) and delete it from docs_fts.
        """
        # TODO(Kata): Implement dual-index upsert with conflict superseding.
        raise NotImplementedError("TODO(Kata): implement HybridMemoryEngine.upsert")

    def bm25_search(self, query: str, limit: int = 10) -> list[str]:
        """Sanitize query tokens, search active docs via FTS5 MATCH ordered by bm25(docs_fts) ASC."""
        # TODO(Kata): Implement FTS5 BM25 sparse search.
        raise NotImplementedError("TODO(Kata): implement HybridMemoryEngine.bm25_search")

    def dense_search(self, query: str, limit: int = 10) -> list[str]:
        """Rank all active docs by cosine_similarity(embed(query), doc_embedding) descending."""
        # TODO(Kata): Implement pure-Python cosine dense search.
        raise NotImplementedError("TODO(Kata): implement HybridMemoryEngine.dense_search")

    def search(self, query: str, *, top_k: int = 5, candidate_k: int = 20) -> list[SearchHit]:
        """Run BM25 + Dense candidate retrieval, merge via rrf_fuse, and return top_k SearchHit items."""
        # TODO(Kata): Implement hybrid search combining bm25_search, dense_search, and rrf_fuse.
        raise NotImplementedError("TODO(Kata): implement HybridMemoryEngine.search")
