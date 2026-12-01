"""Stage 2 Lab: SQLite WAL Durable Execution Engine with Zero-Duplicate Replay."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Callable


class DurableRunEngine:
    def __init__(self, db_path: str | Path) -> None:
        self.conn = sqlite3.connect(str(db_path))
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS step_checkpoints (
                run_id TEXT NOT NULL,
                step_id TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT,
                PRIMARY KEY (run_id, step_id)
            )
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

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

        self.conn.execute(
            "INSERT OR REPLACE INTO step_checkpoints (run_id, step_id, status, result_json) VALUES (?, ?, 'STARTED', NULL)",
            (run_id, step_id),
        )
        self.conn.commit()

        result = activity_fn()

        self.conn.execute(
            "UPDATE step_checkpoints SET status='COMPLETED', result_json=? WHERE run_id=? AND step_id=?",
            (json.dumps(result, ensure_ascii=False), run_id, step_id),
        )
        self.conn.commit()
        return result
