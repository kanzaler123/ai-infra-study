import tempfile
import unittest
from pathlib import Path

from starter import DurableRunEngine


class TestDurableExecution(unittest.TestCase):
    def test_crash_and_replay_zero_duplicate_side_effects(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "wal.db"
            side_effects = {"step1": 0, "step2": 0, "step3": 0}

            def workflow(engine: DurableRunEngine, *, crash_on_step2: bool = False):
                r1 = engine.run_step("run-001", "step1", lambda: self._inc(side_effects, "step1", "logs_ok"))
                if crash_on_step2:
                    raise SystemExit("Simulated SIGKILL before step2 commits")
                r2 = engine.run_step("run-001", "step2", lambda: self._inc(side_effects, "step2", f"patched:{r1}"))
                r3 = engine.run_step("run-001", "step3", lambda: self._inc(side_effects, "step3", f"tested:{r2}"))
                return r3

            # First process crashes after step1 committed
            eng1 = DurableRunEngine(db_path)
            with self.assertRaises(SystemExit):
                workflow(eng1, crash_on_step2=True)
            eng1.close()

            # New process recovers from WAL checkpoint
            eng2 = DurableRunEngine(db_path)
            final_res = workflow(eng2, crash_on_step2=False)
            eng2.close()

            self.assertEqual(final_res, "tested:patched:logs_ok")
            # Critical invariant: step1 was NOT re-executed after crash!
            self.assertEqual(side_effects, {"step1": 1, "step2": 1, "step3": 1})

    @staticmethod
    def _inc(counter: dict[str, int], key: str, value: str) -> str:
        counter[key] += 1
        return value


if __name__ == "__main__":
    unittest.main()
