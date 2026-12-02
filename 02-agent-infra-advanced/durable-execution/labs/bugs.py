"""Production Fault Drills for durable-execution.

Run with:
    python scripts/run-labs.py --node durable-execution --mode bugs
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_in_memory_crash_double_charge() -> None:
    print("=== Drill 1: In-Memory Crash Causing Duplicate Billing vs WAL Replay ===")
    naive_charges = 0

    def naive_run(crash: bool) -> None:
        nonlocal naive_charges
        naive_charges += 1  # step 1: charge card
        if crash:
            raise RuntimeError("Pod OOMKilled before step 2")

    try:
        naive_run(crash=True)
    except RuntimeError:
        naive_run(crash=False)
    print(f"[BUG] In-memory restart re-executed step 1 -> total charges = {naive_charges} (DOUBLE CHARGE!)")
    assert naive_charges == 2

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "wal.db"
        wal_charges = 0

        def charge() -> str:
            nonlocal wal_charges
            wal_charges += 1
            return "tx_001"

        with solution.DurableRunEngine(db) as eng1:
            eng1.run_step("order-42", "charge", charge)
            # Crash happens here before next step!
        with solution.DurableRunEngine(db) as eng2:
            tx = eng2.run_step("order-42", "charge", charge)
            assert tx == "tx_001"
        assert wal_charges == 1
        print(f"[FIX] DurableRunEngine replayed cached tx={tx} -> total charges = {wal_charges}\n")


def drill_2_crash_after_effect_idempotency_window() -> None:
    print("=== Drill 2: Crash-After-Effect Window Mitigated by Idempotency Key ===")
    external_ledger: dict[str, int] = {}

    def idempotent_remote_pay(idem_key: str, amount: int) -> dict[str, int]:
        if idem_key not in external_ledger:
            external_ledger[idem_key] = amount
        return {"ledger_entries": len(external_ledger), "amount": external_ledger[idem_key]}

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "window.db"
        idem_key = solution.make_idempotency_key("order-99", "remote_pay")

        def crash_right_after_remote_call() -> dict[str, int]:
            idempotent_remote_pay(idem_key, 500)
            raise SystemExit("SIGKILL 1ms before local WAL COMMIT!")

        with solution.DurableRunEngine(db) as eng1:
            try:
                eng1.run_step("order-99", "remote_pay", crash_right_after_remote_call)
            except SystemExit:
                print("[BUG] Process crashed AFTER remote payment succeeded but BEFORE local COMPLETED commit.")

        # Recovery retries the in-doubt step using the exact same deterministic idempotency_key
        with solution.DurableRunEngine(db) as eng2:
            res = eng2.run_step("order-99", "remote_pay", lambda: idempotent_remote_pay(idem_key, 500))
            assert res["ledger_entries"] == 1
            assert len(external_ledger) == 1
            print(f"[FIX] Replay reused key={idem_key[:10]}... -> external_ledger entries = {len(external_ledger)} (zero double-pay!)")


if __name__ == "__main__":
    drill_1_in_memory_crash_double_charge()
    drill_2_crash_after_effect_idempotency_window()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
