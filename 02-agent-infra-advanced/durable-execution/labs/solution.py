"""Stage 2 Lab Reference Solution: SQLite WAL Durable Execution Engine with Replay & HITL Suspend."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any, Callable


class SuspendedRunError(Exception):
    """Raised when a workflow pauses at an approval gate so worker memory can be released."""

    def __init__(self, run_id: str, step_id: str, reason: str) -> None:
        self.run_id = run_id
        self.step_id = step_id
        self.reason = reason
        super().__init__(f"Run {run_id} suspended at {step_id}: {reason}")


def make_idempotency_key(run_id: str, step_id: str) -> str:
    """Derive a deterministic idempotency key for (run_id, step_id) to deduplicate external side effects."""
    return hashlib.sha256(f"{run_id}:{step_id}".encode("utf-8")).hexdigest()[:24]


class DurableRunEngine:
    """SQLite WAL-backed durable execution engine guaranteeing zero-duplicate replay after crashes."""

    def __init__(self, db_path: str | Path) -> None:
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=FULL;")
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS step_checkpoints (
                run_id TEXT NOT NULL,
                step_id TEXT NOT NULL,
                status TEXT NOT NULL,
                idempotency_key TEXT NOT NULL,
                result_json TEXT,
                PRIMARY KEY (run_id, step_id)
            );
            CREATE TABLE IF NOT EXISTS approvals (
                run_id TEXT NOT NULL,
                step_id TEXT NOT NULL,
                approved INTEGER NOT NULL,
                reviewer TEXT NOT NULL,
                PRIMARY KEY (run_id, step_id)
            );
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "DurableRunEngine":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def get_completed(self, run_id: str, step_id: str) -> tuple[bool, Any]:
        row = self.conn.execute(
            "SELECT status, result_json FROM step_checkpoints WHERE run_id=? AND step_id=?",
            (run_id, step_id),
        ).fetchone()
        if row and row[0] == "COMPLETED":
            return True, json.loads(row[1])
        return False, None

    def run_step(self, run_id: str, step_id: str, activity_fn: Callable[[], Any]) -> Any:
        done, cached = self.get_completed(run_id, step_id)
        if done:
            return cached

        idem_key = make_idempotency_key(run_id, step_id)
        self.conn.execute(
            """
            INSERT OR REPLACE INTO step_checkpoints (run_id, step_id, status, idempotency_key, result_json)
            VALUES (?, ?, 'STARTED', ?, NULL)
            """,
            (run_id, step_id, idem_key),
        )
        self.conn.commit()

        result = activity_fn()

        self.conn.execute(
            "UPDATE step_checkpoints SET status='COMPLETED', result_json=? WHERE run_id=? AND step_id=?",
            (json.dumps(result, ensure_ascii=False), run_id, step_id),
        )
        self.conn.commit()
        return result

    def wait_approval(self, run_id: str, step_id: str, reason: str) -> dict[str, Any]:
        row = self.conn.execute(
            "SELECT approved, reviewer FROM approvals WHERE run_id=? AND step_id=?",
            (run_id, step_id),
        ).fetchone()
        if row:
            return {"approved": bool(row[0]), "reviewer": row[1]}

        idem_key = make_idempotency_key(run_id, step_id)
        self.conn.execute(
            """
            INSERT OR REPLACE INTO step_checkpoints (run_id, step_id, status, idempotency_key, result_json)
            VALUES (?, ?, 'SUSPENDED', ?, ?)
            """,
            (run_id, step_id, idem_key, json.dumps({"reason": reason}, ensure_ascii=False)),
        )
        self.conn.commit()
        raise SuspendedRunError(run_id, step_id, reason)

    def grant_approval(self, run_id: str, step_id: str, *, approved: bool, reviewer: str = "human") -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO approvals (run_id, step_id, approved, reviewer) VALUES (?, ?, ?, ?)",
            (run_id, step_id, 1 if approved else 0, reviewer),
        )
        self.conn.commit()
