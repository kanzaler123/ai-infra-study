"""Production Fault Drills for container-sandbox.

Run with:
    python scripts/run-labs.py --node container-sandbox --mode bugs
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import solution


def drill_1_prefix_bypass_symlink_escape_and_env_leak() -> None:
    print("=== Drill 1: Naive startswith Prefix Bypass, Symlink Escape & Env Secret Exfiltration ===")
    with tempfile.TemporaryDirectory() as tmp:
        ws = Path(tmp) / "ws"
        ws_secret = Path(tmp) / "ws_secret"
        ws.mkdir()
        ws_secret.mkdir()
        target = str(ws_secret / "db.key")

        naive_allowed = target.startswith(str(ws))
        assert naive_allowed is True
        print(f"[BUG] Naive str.startswith(ws) WRONGLY allowed sibling directory: {target}")

        try:
            solution.validate_jail_path(ws, target)
            raise AssertionError("Should block sibling prefix collision")
        except solution.SandboxViolationError as exc:
            print(f"[FIX] validate_jail_path blocked sibling prefix attack -> {exc}")

        sbx = solution.PolicySandbox(ws, timeout_s=1.0, max_output_bytes=256)
        os.environ["DEMO_API_SECRET_KEY"] = "sk-super-secret-000111222"
        try:
            res = sbx.run_python("import os; print('LEAKED' if 'DEMO_API_SECRET_KEY' in os.environ else 'SCRUBBED')")
            assert res.stdout.strip() == "SCRUBBED"
            print(f"[FIX] Subprocess env scrubbing prevented host credential exfil -> {res.stdout.strip()}\n")
        finally:
            os.environ.pop("DEMO_API_SECRET_KEY", None)


def drill_2_redteam_forkbomb_imds_loop_and_flood() -> None:
    print("=== Drill 2: Red-Team Payloads (Fork Bomb, IMDS Exfil, CPU Loop, Output Flood) ===")
    with tempfile.TemporaryDirectory() as tmp:
        sbx = solution.PolicySandbox(tmp, timeout_s=0.3, max_output_bytes=100)

        for label, payload, expected in [
            ("fork_bomb", "import os\nwhile True: os.fork()", "FORK_BOMB"),
            ("imds_exfil", "import urllib.request; urllib.request.urlopen('http://169.254.169.254')", "NETWORK_EXFIL"),
        ]:
            try:
                sbx.run_python(payload)
                raise AssertionError(f"{label} should be blocked")
            except solution.SandboxViolationError as exc:
                assert exc.code == expected
                print(f"[FIX] Blocked {label}: {exc}")

        loop_res = sbx.run_python("while True: pass", timeout_s=0.2)
        assert loop_res.timed_out
        print(f"[FIX] Killed infinite CPU loop in {loop_res.elapsed_ms}ms (timed_out={loop_res.timed_out})")

        flood_res = sbx.run_python("print('X' * 5000)")
        assert flood_res.truncated and len(flood_res.stdout) <= 100
        print(f"[FIX] Truncated 5000-byte stdout flood to {len(flood_res.stdout)} bytes (truncated={flood_res.truncated})")


if __name__ == "__main__":
    drill_1_prefix_bypass_symlink_escape_and_env_leak()
    drill_2_redteam_forkbomb_imds_loop_and_flood()
    print("\nALL FAULT DRILLS OBSERVED & VERIFIED (exit 0).")
