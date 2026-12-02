"""Production Fault Drills for hybrid-memory.

Run with:
    python scripts/run-labs.py --node hybrid-memory --mode bugs
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_fts5_symbol_crash_and_single_mode_blindspot() -> None:
    print("=== Drill 1: Raw FTS5 Punctuation Crash & Single-Modal Recall Blind Spot ===")
    raw_conn = sqlite3.connect(":memory:")
    raw_conn.execute("CREATE VIRTUAL TABLE t USING fts5(body)")
    raw_conn.execute("INSERT INTO t VALUES ('MCP error code -32602 invalid params')")
    try:
        # Unquoted '-32602' is parsed by FTS5 as NOT column 32602 -> OperationalError!
        raw_conn.execute("SELECT * FROM t WHERE t MATCH 'code: -32602'").fetchall()
    except sqlite3.OperationalError as exc:
        print(f"[BUG] Unsanitized FTS5 MATCH crashed on punctuation/minus sign: {exc}")
    finally:
        raw_conn.close()

    with solution.HybridMemoryEngine(":memory:") as eng:
        eng.upsert("d1", "MCP error code -32602 invalid params", title="MCP")
        eng.upsert("d2", "vLLM prefix cache uses 16-token blocks", title="KV")
        hits = eng.search("code: -32602", top_k=2)
        assert hits and hits[0].doc_id == "d1"
        print(f"[FIX] Sanitized FTS5 + RRF safely retrieved top hit={hits[0].doc_id} (rrf={hits[0].rrf_score})\n")


def drill_2_stale_memory_poisoning() -> None:
    print("=== Drill 2: Memory Poisoning When Outdated Facts Are Not Superseded ===")
    with solution.HybridMemoryEngine(":memory:") as eng_bad:
        eng_bad.upsert("pref_v1", "Team standard tool is conda for Python deps", title="Env")
        eng_bad.upsert("pref_v2", "Team migrated to uv for Python deps", title="Env")
        polluted = [h.doc_id for h in eng_bad.search("conda Python deps", top_k=2)]
        assert "pref_v1" in polluted
        print(f"[BUG] Without supersedes_id, stale fact pref_v1 still ranks top: {polluted}")

    with solution.HybridMemoryEngine(":memory:") as eng_good:
        eng_good.upsert("pref_v1", "Team standard tool is conda for Python deps", title="Env")
        eng_good.upsert("pref_v2", "Team migrated to uv for Python deps", title="Env", supersedes_id="pref_v1")
        clean = [h.doc_id for h in eng_good.search("conda Python deps", top_k=2)]
        assert "pref_v1" not in clean and "pref_v2" in clean
        print(f"[FIX] With supersedes_id tombstoning, only current truth is returned: {clean}")


if __name__ == "__main__":
    drill_1_fts5_symbol_crash_and_single_mode_blindspot()
    drill_2_stale_memory_poisoning()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
