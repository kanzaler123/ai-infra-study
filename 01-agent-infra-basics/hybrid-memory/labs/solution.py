"""Stage 1 Lab Reference Solution: SQLite FTS5 + Pure-Python Cosine Vector + RRF Hybrid Memory & Recall@K."""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from dataclasses import dataclass
from typing import Any, Callable, Sequence


def cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    """Compute cosine similarity between two equal-length numeric vectors (0.0 if zero norm)."""
    if len(a) != len(b) or not a:
        raise ValueError("Vectors must be non-empty and have identical dimension")
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)


def default_embed(text: str, dim: int = 128) -> list[float]:
    """Deterministic zero-dependency hash embedding combining word tokens and char trigrams."""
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
    """Fuse ranked lists using Reciprocal Rank Fusion: score(d) = sum_i 1 / (k + rank_i(d))."""
    scores: dict[str, float] = {}
    for rank, doc_id in enumerate(bm25_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    for rank, doc_id in enumerate(dense_ids, start=1):
        scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))


def evaluate_recall_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    """Compute Recall@K = |retrieved[:k] ∩ relevant| / |relevant|."""
    if k <= 0 or not relevant:
        return 0.0
    top_k = set(retrieved[:k])
    return len(top_k & relevant) / len(relevant)


def _tokenize_for_fts(text: str) -> str:
    """Split ASCII identifiers and individual CJK characters so FTS5 unicode61 indexes both."""
    tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", text)
    return " ".join(tokens)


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
        combined = f"{title}\n{text}".strip()
        emb = self.embed_fn(combined)
        fts_tokens = _tokenize_for_fts(combined)
        with self.conn:
            if supersedes_id:
                self.conn.execute(
                    "UPDATE docs SET active = 0, superseded_by = ? WHERE doc_id = ?",
                    (doc_id, supersedes_id),
                )
                self.conn.execute("DELETE FROM docs_fts WHERE doc_id = ?", (supersedes_id,))
            self.conn.execute(
                """
                INSERT OR REPLACE INTO docs (doc_id, title, text, embedding_json, active, superseded_by)
                VALUES (?, ?, ?, ?, 1, NULL)
                """,
                (doc_id, title, text, json.dumps(emb)),
            )
            self.conn.execute("DELETE FROM docs_fts WHERE doc_id = ?", (doc_id,))
            self.conn.execute(
                "INSERT INTO docs_fts (doc_id, indexed_tokens) VALUES (?, ?)",
                (doc_id, fts_tokens),
            )

    def bm25_search(self, query: str, limit: int = 10) -> list[str]:
        tokens = re.findall(r"[A-Za-z0-9_]+|[\u4e00-\u9fff]", query)
        if not tokens:
            return []
        fts_query = " OR ".join(f'"{tok}"' for tok in tokens)
        rows = self.conn.execute(
            """
            SELECT d.doc_id
            FROM docs_fts f
            JOIN docs d ON d.doc_id = f.doc_id
            WHERE docs_fts MATCH ? AND d.active = 1
            ORDER BY bm25(docs_fts) ASC, d.doc_id ASC
            LIMIT ?
            """,
            (fts_query, limit),
        ).fetchall()
        return [r[0] for r in rows]

    def dense_search(self, query: str, limit: int = 10) -> list[str]:
        q_vec = self.embed_fn(query)
        rows = self.conn.execute("SELECT doc_id, embedding_json FROM docs WHERE active = 1").fetchall()
        scored = [
            (doc_id, cosine_similarity(q_vec, json.loads(emb_json)))
            for doc_id, emb_json in rows
        ]
        scored.sort(key=lambda item: (-item[1], item[0]))
        return [doc_id for doc_id, _ in scored[:limit]]

    def search(self, query: str, *, top_k: int = 5, candidate_k: int = 20) -> list[SearchHit]:
        bm25_ids = self.bm25_search(query, limit=candidate_k)
        dense_ids = self.dense_search(query, limit=candidate_k)
        bm25_rank = {d: i for i, d in enumerate(bm25_ids, start=1)}
        dense_rank = {d: i for i, d in enumerate(dense_ids, start=1)}
        fused = rrf_fuse(bm25_ids, dense_ids, k=self.rrf_k)[:top_k]
        if not fused:
            return []
        top_ids = [d for d, _ in fused]
        ph = ",".join("?" for _ in top_ids)
        meta = {
            row[0]: (row[1], row[2])
            for row in self.conn.execute(f"SELECT doc_id, title, text FROM docs WHERE doc_id IN ({ph})", top_ids)
        }
        return [
            SearchHit(
                doc_id=doc_id,
                title=meta[doc_id][0],
                text=meta[doc_id][1],
                rrf_score=round(score, 6),
                bm25_rank=bm25_rank.get(doc_id),
                dense_rank=dense_rank.get(doc_id),
            )
            for doc_id, score in fused
        ]
