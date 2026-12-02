"""Stage 2 Kata Exercise: SQLite WAL Durable Execution Engine with Replay & HITL Suspend.

Implement the TODO(Kata) functions/methods below, then verify with:
    python scripts/run-labs.py --node durable-execution
"""

from __future__ import annotations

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
    """Derive a deterministic 24-hex-char SHA-256 idempotency key from f'{run_id}:{step_id}'."""
    # TODO(Kata): Compute deterministic sha256(f"{run_id}:{step_id}").hexdigest()[:24].
    raise NotImplementedError("TODO(Kata): implement make_idempotency_key")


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
        """Return (True, decoded_result) if (run_id, step_id) is COMPLETED in SQLite; else (False, None)."""
        # TODO(Kata): Query step_checkpoints for COMPLETED status and deserialize result_json.
        raise NotImplementedError("TODO(Kata): implement DurableRunEngine.get_completed")

    def run_step(self, run_id: str, step_id: str, activity_fn: Callable[[], Any]) -> Any:
        """Execute activity_fn durably:
        1. If already COMPLETED, return cached result without invoking activity_fn.
        2. Otherwise write & commit STARTED (with make_idempotency_key), execute activity_fn(),
           then update & commit COMPLETED with JSON-serialized result.
        """
        # TODO(Kata): Implement memoized replay + WAL write-ahead STARTED -> COMPLETED commit.
        raise NotImplementedError("TODO(Kata): implement DurableRunEngine.run_step")

    def wait_approval(self, run_id: str, step_id: str, reason: str) -> dict[str, Any]:
        """Check approvals table; if present return {'approved': bool, 'reviewer': str},
        otherwise record SUSPENDED in step_checkpoints and raise SuspendedRunError.
        """
        # TODO(Kata): Implement stateless HITL approval check and suspend persistence.
        raise NotImplementedError("TODO(Kata): implement DurableRunEngine.wait_approval")

    def grant_approval(self, run_id: str, step_id: str, *, approved: bool, reviewer: str = "human") -> None:
        """Persist human approval decision in approvals table so the run can resume."""
        # TODO(Kata): Insert or replace approval decision and commit.
        raise NotImplementedError("TODO(Kata): implement DurableRunEngine.grant_approval")
