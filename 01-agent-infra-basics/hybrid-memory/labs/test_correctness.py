"""Correctness test suite for hybrid-memory Kata."""

from __future__ import annotations

import importlib
import os
import sys
import unittest
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

MOD = importlib.import_module(os.environ.get("LAB_TARGET", "exercise"))
HybridMemoryEngine = MOD.HybridMemoryEngine
cosine_similarity = MOD.cosine_similarity
evaluate_recall_at_k = MOD.evaluate_recall_at_k
rrf_fuse = MOD.rrf_fuse


class TestHybridMemory(unittest.TestCase):
    def test_cosine_similarity_properties(self):
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [1.0, 0.0]), 1.0, places=5)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0, places=5)
        self.assertAlmostEqual(cosine_similarity([0.0, 0.0], [1.0, 2.0]), 0.0, places=5)
        with self.assertRaises(ValueError):
            cosine_similarity([1.0], [1.0, 2.0])

    def test_rrf_fuse_promotes_consensus_document(self):
        # d_both ranks #2 in both lists -> 2/(60+2)=0.03226 > single-list #1 (1/61=0.01639)
        fused = rrf_fuse(["d_bm25_only", "d_both"], ["d_dense_only", "d_both"], k=60)
        self.assertEqual(fused[0][0], "d_both")
        self.assertAlmostEqual(fused[0][1], 2.0 / 62.0, places=6)

    def test_evaluate_recall_at_k(self):
        self.assertAlmostEqual(evaluate_recall_at_k(["a", "b", "c", "d"], {"b", "d"}, k=2), 0.5)
        self.assertAlmostEqual(evaluate_recall_at_k(["a", "b", "c", "d"], {"b", "d"}, k=4), 1.0)
        self.assertEqual(evaluate_recall_at_k(["a"], set(), k=3), 0.0)

    def test_hybrid_outperforms_single_mode_across_exact_and_semantic_queries(self):
        # Controlled semantic embedding where synonyms map to the same basis axis
        semantic_axes = {
            "gpu_mem": ["pagedattention", "显存碎片", "kv", "fragmentation", "block"],
            "auth": ["oauth", "token", "login", "认证"],
            "sandbox": ["docker", "seccomp", "isolation", "沙箱"],
        }

        def controlled_embed(text: str) -> list[float]:
            low = text.lower()
            return [
                float(sum(1 for kw in kws if kw in low))
                for kws in semantic_axes.values()
            ]

        with HybridMemoryEngine(":memory:", embed_fn=controlled_embed, rrf_k=60) as engine:
            engine.upsert("doc_err", "Check CUDA_ERROR_ILLEGAL_ADDRESS bounds in kernel.", title="GPU Error")
            engine.upsert("doc_kv", "Use PagedAttention block tables for KV cache allocation.", title="KV Cache")
            engine.upsert("doc_auth", "Rotate OAuth token every 15 minutes.", title="Auth")
            engine.upsert("doc_sbx", "Run untrusted code inside hardened Docker sandbox.", title="Sandbox")

            # Query 1: Exact symbol (BM25 nails doc_err; semantic vector is zero)
            q1_bm25 = engine.bm25_search("CUDA_ERROR_ILLEGAL_ADDRESS", limit=2)
            self.assertEqual(q1_bm25[0], "doc_err")

            # Query 2: Semantic paraphrase (zero lexical overlap with doc_kv, dense nails doc_kv)
            q2_dense = engine.dense_search("如何解决显存碎片问题", limit=2)
            self.assertEqual(q2_dense[0], "doc_kv")

            # Hybrid search achieves Recall@2 = 1.0 on BOTH queries!
            h1 = [h.doc_id for h in engine.search("CUDA_ERROR_ILLEGAL_ADDRESS", top_k=2)]
            h2 = [h.doc_id for h in engine.search("如何解决显存碎片问题", top_k=2)]
            avg_recall = (
                evaluate_recall_at_k(h1, {"doc_err"}, k=2)
                + evaluate_recall_at_k(h2, {"doc_kv"}, k=2)
            ) / 2.0
            self.assertEqual(avg_recall, 1.0)

    def test_superseding_deactivates_stale_memory(self):
        with HybridMemoryEngine(":memory:") as engine:
            engine.upsert("m_old", "Always manage Python with conda environments.", title="Pref")
            engine.upsert("m_new", "Migrated all Python projects to uv.", title="Pref", supersedes_id="m_old")
            hits = engine.search("conda Python environment", top_k=5)
            ids = [h.doc_id for h in hits]
            self.assertNotIn("m_old", ids)
            self.assertIn("m_new", ids)


if __name__ == "__main__":
    unittest.main()
